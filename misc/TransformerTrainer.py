import pandas as pd
from sklearn.model_selection import train_test_split

import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import random
import time
import matplotlib.pyplot as plt

class TransformerTrainer:
    """Handles random search, model training, saving/loading, and evaluation."""

    def __init__(self, X_train, y_train, X_test, y_test, num_trials=50, device="cpu"):
        self.X_train = X_train
        self.y_train = y_train
        self.X_test = X_test
        self.y_test = y_test
        self.num_trials = num_trials
        self.device = torch.device(device)
        self.best_model = None
        self.best_params = None
        self.best_loss = float("inf")

        self.param_grid = {
            "embed_dim": [32, 64, 96, 128, 256],
            "num_heads": [2, 3, 4, 8],
            "num_layers": [2, 3, 4, 6],
            "ff_dim": [32, 64, 96, 128, 256, 512],
            "dropout": [0.1, 0.2, 0.25, 0.3]
        }


    def sample_hyperparameters(self):
        return {
            "embed_dim": random.choice(self.param_grid["embed_dim"]),
            "num_heads": random.choice(self.param_grid["num_heads"]),
            "num_layers": random.choice(self.param_grid["num_layers"]),
            "ff_dim": random.choice(self.param_grid["ff_dim"]),
            "dropout": random.choice(self.param_grid["dropout"]),
        }


    def train_and_evaluate(self, params, lr=0.001, epochs=5):
        model = TimeSeriesTransformer(input_dim=self.X_train.shape[-1], **params).to(self.device)
        optimizer = optim.Adam(model.parameters(), lr=lr)
        loss_fn = nn.MSELoss()

        X_train_tensor = torch.tensor(self.X_train, dtype=torch.float32).to(self.device)
        y_train_tensor = torch.tensor(self.y_train, dtype=torch.float32).unsqueeze(1).to(self.device)
        X_test_tensor = torch.tensor(self.X_test, dtype=torch.float32).to(self.device)
        y_test_tensor = torch.tensor(self.y_test, dtype=torch.float32).unsqueeze(1).to(self.device)

        epochs = epochs
        for _ in range(epochs):
            model.train()
            optimizer.zero_grad()
            predictions = model(X_train_tensor)
            loss = loss_fn(predictions, y_train_tensor)
            loss.backward()
            optimizer.step()

        model.eval()
        with torch.no_grad():
            val_predictions = model(X_test_tensor)
            val_loss = loss_fn(val_predictions, y_test_tensor)

        return model, val_loss.item()


    def run_random_search(self, search_lr=0.001, search_epochs=5):
        for trial in range(self.num_trials):
            sampled_params = self.sample_hyperparameters()
            print(f"Trial {trial + 1}/{self.num_trials}: Testing {sampled_params}")
            model, val_loss = self.train_and_evaluate(sampled_params, lr=search_lr, search_epochs)
            print(f"Validation Loss: {val_loss:.4f}")

            if val_loss < self.best_loss:
                self.best_loss = val_loss
                self.best_params = sampled_params
                self.best_model = model

        torch.save(self.best_model.state_dict(), "best_untrained_model.pth")
        print("Best Hyperparameters Found:", self.best_params)
        print("Best Validation Loss:", self.best_loss)


def train_best_model(self, lr=0.001, epochs=50, patience=5):
    final_model = TimeSeriesTransformer(input_dim=self.X_train.shape[-1], **self.best_params).to(self.device)
    final_model.load_state_dict(torch.load("best_untrained_model.pth"))
    optimizer = optim.Adam(final_model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()

    X_train_tensor = torch.tensor(self.X_train, dtype=torch.float32).to(self.device)
    y_train_tensor = torch.tensor(self.y_train, dtype=torch.float32).unsqueeze(1).to(self.device)

    best_val_loss = float("inf")
    patience_counter = 0

    for epoch in range(epochs):
        final_model.train()
        optimizer.zero_grad()
        predictions = final_model(X_train_tensor)
        loss = loss_fn(predictions, y_train_tensor)
        loss.backward()
        optimizer.step()

        if epoch % 5 == 0:
            print(f"Epoch {epoch}: Loss = {loss.item():.4f}")

        # Early stopping logic
        if loss.item() < best_val_loss:
            best_val_loss = loss.item()
            patience_counter = 0
            torch.save(final_model.state_dict(), "trained_model.pth")  # Save the best model
        else:
            patience_counter += 1
            if patience_counter >= patience:
                print(f"Early stopping triggered at epoch {epoch}")
                break

    return final_model


    def evaluate_and_visualize(self, trained_model=trained_model, num_samples=8):
        # trained_model = TimeSeriesTransformer(input_dim=self.X_train.shape[-1], **self.best_params).to(self.device)
        # trained_model.load_state_dict(torch.load("trained_model.pth"))
        # trained_model.eval()

        X_test_tensor = torch.tensor(self.X_test, dtype=torch.float32).to(self.device)
        y_test_tensor = torch.tensor(self.y_test, dtype=torch.float32).unsqueeze(1).to(self.device)

        with torch.no_grad():
            y_pred = trained_model(X_test_tensor)

        y_pred_np = y_pred.cpu().numpy().flatten()
        y_true_np = y_test_tensor.cpu().numpy().flatten()

        sample_indices = np.random.choice(len(self.X_test), num_samples, replace=False)
        fig, axes = plt.subplots(num_samples, 1, figsize=(10, 8))

        for i, idx in enumerate(sample_indices):
            x_series = self.X_test[idx][:, 3]  # Extract 'close' price series, check this index
            true_val = y_true_np[idx]
            pred_val = y_pred_np[idx]

            axes[i].plot(range(len(x_series)), x_series, label="Lookback Window (X_test)", color='blue')
            axes[i].axvline(len(x_series), linestyle="--", color="gray")
            axes[i].scatter(len(x_series), true_val, color="green", marker="o", label="True Close")
            axes[i].scatter(len(x_series), pred_val, color="red", marker="x", label="Predicted Close")
            axes[i].legend()
            axes[i].set_title(f"Sample {i+1}")

        plt.tight_layout()
        plt.show()






# use TransformerTrainer class to perform random search and train the transformer

def main():
    # df = ....
    # X, y = create_training_data() # see below function
    # X_train, y_train, X_test, y_test = ....
    # normalize or standardize data ...

    trainer = TransformerTrainer(X_train, y_train, X_test, y_test, num_trials=50)
    trainer.run_random_search(search_lr=0.001, search_epochs=5)
    trained_model = trainer.train_best_model(epochs=100, patience=10)
    trainer.evaluate_and_visualize()





# use to create the dataset
def create_training_data(df, min_lookback=12, max_lookback=128, forecast_horizon=5):
    """
    Prepare X (lookback window) and y (future close price) for training.

    :param df: DataFrame with columns ['open', 'high', 'low', 'close', 'volume']
    :param min_lookback: Minimum lookback window size
    :param max_lookback: Maximum lookback window size
    :param forecast_horizon: Number of bars ahead to predict
    :return: X (features), y (targets)
    """
    X, y = [], []

    for i in range(len(df) - forecast_horizon):
        lookback_window = np.random.randint(min_lookback, max_lookback + 1)

        split = i + lookback_window
        X.append(df.iloc[i:split].values)
        y.append(df.iloc[split:split + forecast_horizon]["close"])

    return np.array(X), np.array(y)


df = pd.read_csv("crypto_data.csv")  # Example CSV file

X, y = create_training_data(df)

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)  # No shuffling to maintain time order

print(f"Training samples: {X_train.shape[0]}, Testing samples: {X_test.shape[0]}")
