# -*- coding: utf-8 -*-
"""
Ho mo hinh 3: Deep Learning - Denoising MLP Autoencoder (PyTorch).

Dac diem thiet ke:
- Kien truc co gian theo so chieu dau vao `d`:
  * d >= 50 (58): [32, 16, 8]
  * 35 <= d < 50 (42): [24, 12, 6]
  * d < 35 (29): [20, 10, 5]
- Dung LayerNorm + SiLU + Dropout(0.1) + nhieu Gaussian (sigma=0.05) luc train
  de tranh hoc ham dong nhat (identity mapping) tren 588 cua so train.
- Early stopping theo MSE loss tren `val_normal`.
- Luon luu `state_dict` tren CPU va load bang `map_location="cpu", weights_only=True`
  de tuong thich hoan toall giua Google Colab GPU va may cuc bo CPU.
"""
from __future__ import annotations

import copy
import json
import os
import random

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def default_hidden_dims(input_dim: int) -> list[int]:
    if input_dim >= 50:
        return [32, 16, 8]
    if input_dim >= 35:
        return [24, 12, 6]
    if input_dim >= 20:
        return [20, 10, 5]
    return [max(8, input_dim * 2 // 3), max(4, input_dim // 3), max(2, input_dim // 6)]


class MLPAutoencoder(nn.Module):
    def __init__(
        self,
        input_dim: int,
        hidden_dims: list[int] | None = None,
        dropout: float = 0.10,
    ) -> None:
        super().__init__()
        if hidden_dims is None:
            hidden_dims = default_hidden_dims(input_dim)
        self.input_dim = int(input_dim)
        self.hidden_dims = [int(h) for h in hidden_dims]
        self.dropout = float(dropout)

        enc_layers: list[nn.Module] = []
        prev = self.input_dim
        for i, h in enumerate(self.hidden_dims):
            enc_layers.append(nn.Linear(prev, h))
            enc_layers.append(nn.LayerNorm(h))
            enc_layers.append(nn.SiLU())
            if i < len(self.hidden_dims) - 1 and self.dropout > 0:
                enc_layers.append(nn.Dropout(self.dropout))
            prev = h
        self.encoder = nn.Sequential(*enc_layers)

        dec_layers: list[nn.Module] = []
        rev_dims = list(reversed(self.hidden_dims[:-1]))
        prev = self.hidden_dims[-1]
        for h in rev_dims:
            dec_layers.append(nn.Linear(prev, h))
            dec_layers.append(nn.LayerNorm(h))
            dec_layers.append(nn.SiLU())
            if self.dropout > 0:
                dec_layers.append(nn.Dropout(self.dropout))
            prev = h
        dec_layers.append(nn.Linear(prev, self.input_dim))
        self.decoder = nn.Sequential(*dec_layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        z = self.encoder(x)
        return self.decoder(z)


def resolve_device(device_str: str = "auto") -> torch.device:
    if device_str == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(device_str)


class AutoencoderDetector:
    """Wrapper huan luyen, suy luan (RMSE tai tao) va luu/nap Autoencoder."""

    def __init__(
        self,
        input_dim: int,
        hidden_dims: list[int] | None = None,
        dropout: float = 0.10,
        noise_std: float = 0.05,
        clip_value: float | None = 6.0,
        lr: float = 1e-3,
        weight_decay: float = 1e-4,
        batch_size: int = 32,
        max_epochs: int = 300,
        patience: int = 25,
        seed: int = 20261226,
        device: str = "auto",
    ) -> None:
        self.input_dim = int(input_dim)
        self.hidden_dims = list(hidden_dims) if hidden_dims is not None else default_hidden_dims(self.input_dim)
        self.dropout = float(dropout)
        self.noise_std = float(noise_std)
        self.clip_value = clip_value
        self.lr = float(lr)
        self.weight_decay = float(weight_decay)
        self.batch_size = int(batch_size)
        self.max_epochs = int(max_epochs)
        self.patience = int(patience)
        self.seed = int(seed)
        self.device = resolve_device(device)

        seed_everything(self.seed)
        self.model = MLPAutoencoder(
            input_dim=self.input_dim,
            hidden_dims=self.hidden_dims,
            dropout=self.dropout,
        ).to(self.device)

        self.best_epoch_: int = 0
        self.best_val_mse_: float = float("inf")
        self.final_train_mse_: float = float("inf")
        self.epochs_run_: int = 0

    def _clip(self, X: np.ndarray) -> np.ndarray:
        if self.clip_value is not None and self.clip_value > 0:
            return np.clip(X, -self.clip_value, self.clip_value)
        return X

    def fit(self, X_train: np.ndarray, X_val: np.ndarray) -> "AutoencoderDetector":
        seed_everything(self.seed)
        Xtr = self._clip(np.asarray(X_train, dtype=np.float32))
        Xva = self._clip(np.asarray(X_val, dtype=np.float32))

        ds_tr = TensorDataset(torch.from_numpy(Xtr))
        dl_tr = DataLoader(ds_tr, batch_size=self.batch_size, shuffle=True)
        t_val = torch.from_numpy(Xva).to(self.device)

        optimizer = torch.optim.AdamW(self.model.parameters(), lr=self.lr, weight_decay=self.weight_decay)
        criterion = nn.MSELoss()

        best_state = copy.deepcopy(self.model.state_dict())
        best_val = float("inf")
        best_ep = 0
        no_improve = 0

        for epoch in range(1, self.max_epochs + 1):
            self.model.train()
            tr_loss_sum = 0.0
            n_seen = 0
            for (batch_x,) in dl_tr:
                batch_x = batch_x.to(self.device)
                if self.noise_std > 0:
                    noisy_x = batch_x + torch.randn_like(batch_x) * self.noise_std
                else:
                    noisy_x = batch_x
                optimizer.zero_grad()
                recon = self.model(noisy_x)
                loss = criterion(recon, batch_x)
                loss.backward()
                optimizer.step()
                bs = int(batch_x.size(0))
                tr_loss_sum += float(loss.item()) * bs
                n_seen += bs

            tr_mse = tr_loss_sum / max(n_seen, 1)

            self.model.eval()
            with torch.no_grad():
                val_recon = self.model(t_val)
                val_mse = float(criterion(val_recon, t_val).item())

            self.epochs_run_ = epoch
            self.final_train_mse_ = tr_mse

            if val_mse < best_val - 1e-7:
                best_val = val_mse
                best_ep = epoch
                best_state = copy.deepcopy(self.model.state_dict())
                no_improve = 0
            else:
                no_improve += 1
                if no_improve >= self.patience:
                    break

        self.model.load_state_dict(best_state)
        self.model.eval()
        self.best_epoch_ = best_ep
        self.best_val_mse_ = best_val
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        X_arr = np.asarray(X, dtype=np.float32)
        if X_arr.ndim == 1:
            X_arr = X_arr[None, :]
        X_arr = self._clip(X_arr)
        self.model.eval()
        with torch.no_grad():
            tx = torch.from_numpy(X_arr).to(self.device)
            recon = self.model(tx)
            mse_per_sample = torch.mean((tx - recon) ** 2, dim=1)
            rmse = torch.sqrt(mse_per_sample)
        return rmse.detach().cpu().numpy().astype(np.float64)

    def save(self, model_path: str, meta_path: str) -> None:
        # Luon chuyen trong so ve CPU truoc khi luu de nap an toan tren may khong GPU
        cpu_state = {k: v.detach().cpu() for k, v in self.model.state_dict().items()}
        torch.save(cpu_state, model_path)
        meta = {
            "input_dim": self.input_dim,
            "hidden_dims": self.hidden_dims,
            "dropout": self.dropout,
            "noise_std": self.noise_std,
            "clip_value": self.clip_value,
            "lr": self.lr,
            "weight_decay": self.weight_decay,
            "batch_size": self.batch_size,
            "max_epochs": self.max_epochs,
            "patience": self.patience,
            "seed": self.seed,
            "best_epoch": self.best_epoch_,
            "epochs_run": self.epochs_run_,
            "best_val_mse": round(self.best_val_mse_, 6),
            "final_train_mse": round(self.final_train_mse_, 6),
        }
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, model_path: str, meta_path: str, device: str = "cpu") -> "AutoencoderDetector":
        if not os.path.exists(meta_path):
            raise FileNotFoundError(f"Khong tim thay file meta AE: {meta_path}")
        with open(meta_path, "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        det = cls(
            input_dim=meta["input_dim"],
            hidden_dims=meta["hidden_dims"],
            dropout=meta["dropout"],
            noise_std=meta.get("noise_std", 0.0),
            clip_value=meta.get("clip_value", None),
            seed=meta.get("seed", 20261226),
            device=device,
        )
        state = torch.load(model_path, map_location="cpu", weights_only=True)
        det.model.load_state_dict(state)
        det.model.to(det.device)
        det.model.eval()
        det.best_epoch_ = int(meta.get("best_epoch", 0))
        det.epochs_run_ = int(meta.get("epochs_run", 0))
        det.best_val_mse_ = float(meta.get("best_val_mse", 0.0))
        det.final_train_mse_ = float(meta.get("final_train_mse", 0.0))
        return det
