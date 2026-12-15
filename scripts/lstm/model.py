"""BondSeqModel: sequence network parameterized by ModelConfig.

Cell (lstm/gru) + head (k = softmax over 1..N; delta_k = {-1,0,+1}). The output
of the last frame of the window is used as the prediction; bidirectional is
allowed because the movies are offline.
"""

from torch import nn

from .config import ModelConfig


class BondSeqModel(nn.Module):
    def __init__(self, cfg: ModelConfig, n_features: int, n_classes: int) -> None:
        super().__init__()
        self.cfg = cfg
        rnn_kwargs = {
            "input_size": n_features,
            "hidden_size": cfg.hidden,
            "num_layers": cfg.layers,
            "batch_first": True,
            "bidirectional": cfg.bidirectional,
            "dropout": cfg.dropout if cfg.layers > 1 else 0.0,
        }
        if cfg.cell == "lstm":
            self.rnn = nn.LSTM(**rnn_kwargs)
        elif cfg.cell == "gru":
            self.rnn = nn.GRU(**rnn_kwargs)
        else:
            raise ValueError(f"cell not supported yet: {cfg.cell}")
        feat_dim = cfg.hidden * (2 if cfg.bidirectional else 1)
        self.head = nn.Linear(feat_dim, n_classes)

    def forward(self, x):
        out, _ = self.rnn(x)
        return self.head(out[:, -1, :])
