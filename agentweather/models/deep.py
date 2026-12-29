"""PyTorch LSTM: encodes the last 72 hours, then decodes 24 hours with known future context."""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from ..config import HORIZON, TARGETS, config
from ..features import CORE, WIND, calendar
from .base import Forecaster

LOOKBACK, HIDDEN, EPOCHS, BATCH = 72, 64, 14, 128


class Net(nn.Module):
    def __init__(self, channels, extra, probability):
        super().__init__()
        self.lstm = nn.LSTM(channels, HIDDEN, batch_first=True)
        self.head = nn.Sequential(nn.Linear(HIDDEN + extra, 96), nn.ReLU(), nn.Dropout(0.1), nn.Linear(96, 1))
        self.probability = probability

    def forward(self, seq, ctx):
        _, (h, _) = self.lstm(seq)
        out = self.head(torch.cat([h[-1][:, None].expand(-1, HORIZON, -1), ctx], dim=-1)).squeeze(-1)
        return out


class LSTMForecaster(Forecaster):
    name, family = "lstm", "Deep learning"

    @property
    def probability(self):
        return TARGETS[self.target].kind == "probability"

    def _arrays(self, data, origins):
        history = data.inputs[CORE].assign(**{c: data.inputs[c] / data.wind_level for c in WIND})
        channels = np.column_stack([history.to_numpy(float), calendar(data.index).to_numpy()])
        seq = channels[origins[:, None] + np.arange(1 - LOOKBACK, 1)]
        aligned, _ = data.aligned(self.target, origins)
        cal, _ = data.future_calendar(origins)
        horizon = np.broadcast_to(np.arange(1, HORIZON + 1)[None, :, None] / HORIZON, (len(origins), HORIZON, 1))
        return seq, np.concatenate([aligned, cal, horizon], axis=2)

    def _scaled(self, seq, ctx):
        seq = np.nan_to_num((seq - self.seq_mean) / self.seq_std)
        ctx = np.nan_to_num((ctx - self.ctx_mean) / self.ctx_std)
        return torch.tensor(seq, dtype=torch.float32), torch.tensor(ctx, dtype=torch.float32)

    def fit(self, data, origins):
        torch.manual_seed(config()["training"]["random_state"])
        seq, ctx = self._arrays(data, origins)
        self.seq_mean, self.seq_std = np.nanmean(seq, (0, 1)), np.nanstd(seq, (0, 1)) + 1e-6
        self.ctx_mean, self.ctx_std = np.nanmean(ctx, (0, 1)), np.nanstd(ctx, (0, 1)) + 1e-6
        delta = (data.y(self.target, origins) - data.anchor(self.target, origins)) / data.scale(self.target, origins)
        self.y_mean, self.y_std = (0.0, 1.0) if self.probability else (float(np.nanmean(delta)),
                                                                     float(np.nanstd(delta)) + 1e-6)
        mask = torch.tensor(~np.isnan(delta))
        y = torch.tensor(np.nan_to_num((delta - self.y_mean) / self.y_std), dtype=torch.float32)
        seq, ctx = self._scaled(seq, ctx)
        self.shape = (seq.shape[-1], ctx.shape[-1])
        net = Net(*self.shape, self.probability)
        steps = EPOCHS * (len(seq) // BATCH + 1)
        opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=1e-3)
        schedule = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=3e-3, total_steps=steps)
        loss_fn = nn.BCEWithLogitsLoss() if self.probability else nn.MSELoss()
        net.train()
        for _ in range(EPOCHS):
            for batch in torch.randperm(len(seq)).split(BATCH):
                m = mask[batch]
                if m.any():
                    loss = loss_fn(net(seq[batch], ctx[batch])[m], y[batch][m])
                    opt.zero_grad()
                    loss.backward()
                    nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                    opt.step()
                schedule.step()
        self.weights = {k: v.numpy() for k, v in net.state_dict().items()}   # plain arrays, safe to pickle
        return self

    def raw(self, data, origins):
        net = Net(*self.shape, self.probability)
        net.load_state_dict({k: torch.tensor(v) for k, v in self.weights.items()})
        net.eval()
        seq, ctx = self._scaled(*self._arrays(data, origins))
        with torch.no_grad():
            out = torch.cat([net(s, c) for s, c in zip(seq.split(512), ctx.split(512))]).numpy()
        if self.probability:
            return 1 / (1 + np.exp(-out))
        return (out * self.y_std + self.y_mean) * data.scale(self.target, origins) + data.anchor(self.target, origins)


MODELS = {"lstm": LSTMForecaster}
