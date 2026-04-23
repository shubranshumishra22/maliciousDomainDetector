"""
Neural Network Training Script for Malicious Domain Detection
Trains MLP classifier and saves model artifacts with feature statistics
"""

import pandas as pd
import numpy as np
import pickle
import json
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import warnings
warnings.filterwarnings('ignore')


class MaliciousDomainTrainer:
    """
    Train and evaluate neural network for domain classification
    """
    
    def __init__(self, data_path, model_dir='../models'):
        """
        Initialize trainer
        
        Args:
            data_path: Path to All.csv dataset
            model_dir: Directory to save model artifacts
        """
        self.data_path = data_path
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(exist_ok=True)
        
        self.model = None
        self.scaler = None
        self.label_encoder = None
        self.feature_stats = {}
        self.feature_columns = []
        
    def load_and_prepare_data(self):
        """
        Load dataset and prepare for training
        """
        print("📊 Loading dataset...")
        df = pd.read_csv(self.data_path)
        
        print(f"   Dataset shape: {df.shape}")
        print(f"   Total samples: {len(df)}")
        
        # Separate features and target
        # Last column is the target (URL_Type_obf_Type)
        self.feature_columns = df.columns[:-1].tolist()
        X = df[self.feature_columns].values
        y = df.iloc[:, -1].values
        
        print(f"   Features: {len(self.feature_columns)}")
        print(f"   Classes: {np.unique(y)}")
        
        # Handle NaN values - replace with column mean
        print("\n🔧 Handling missing values...")
        df_features = df[self.feature_columns]
        
        # Calculate statistics BEFORE filling NaN (for fallback during inference)
        self.feature_stats = {}
        for col in self.feature_columns:
            col_data = df_features[col].dropna()
            if len(col_data) > 0:
                self.feature_stats[col] = {
                    'mean': float(col_data.mean()),
                    'median': float(col_data.median()),
                    'std': float(col_data.std()),
                    'min': float(col_data.min()),
                    'max': float(col_data.max())
                }
            else:
                self.feature_stats[col] = {
                    'mean': 0.0, 'median': 0.0, 'std': 0.0, 'min': 0.0, 'max': 0.0
                }
        
        # Fill NaN and inf with mean for training
        for i, col in enumerate(self.feature_columns):
            col_mean = self.feature_stats[col]['mean']
            # Replace both NaN and inf values
            X[:, i] = np.nan_to_num(X[:, i], nan=col_mean, posinf=col_mean, neginf=col_mean)
        
        nan_count = np.isnan(X).sum()
        inf_count = np.isinf(X).sum()
        print(f"   NaN values handled: {nan_count}")
        print(f"   Inf values handled: {inf_count}")
        
        # Encode labels
        print("\n🏷️  Encoding labels...")
        self.label_encoder = LabelEncoder()
        y_encoded = self.label_encoder.fit_transform(y)
        
        print(f"   Label mapping:")
        for i, label in enumerate(self.label_encoder.classes_):
            count = np.sum(y_encoded == i)
            print(f"      {label}: {count} samples (class {i})")
        
        return X, y_encoded
    
    def train_model(self, X, y, test_size=0.2, random_state=42):
        """
        Train Multi-Layer Perceptron classifier
        
        Args:
            X: Feature matrix
            y: Target labels
            test_size: Proportion of test set
            random_state: Random seed
        """
        # Split data
        print(f"\n📂 Splitting data (test size: {test_size})...")
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y
        )
        
        print(f"   Training samples: {len(X_train)}")
        print(f"   Test samples: {len(X_test)}")
        
        # Clean any remaining NaN/inf values after split
        X_train = np.nan_to_num(X_train, nan=0.0, posinf=1e10, neginf=-1e10)
        X_test = np.nan_to_num(X_test, nan=0.0, posinf=1e10, neginf=-1e10)
        
        # Scale features
        print("\n⚖️  Scaling features...")
        self.scaler = StandardScaler()
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        print(f"   Feature scaling applied")
        print(f"   Mean: {self.scaler.mean_[:5]}... (first 5)")
        print(f"   Std: {self.scaler.scale_[:5]}... (first 5)")
        
        # Train Neural Network with improved parameters to reduce false positives
        print("\n🧠 Training Neural Network (MLP)...")
        print("   Architecture: 4 hidden layers [256, 128, 64, 32]")
        print("   Activation: ReLU")
        print("   Solver: Adam (learning_rate=0.0001)")
        print("   Max iterations: 1000")
        print("   Alpha (L2 regularization): 0.001")
        
        self.model = MLPClassifier(
            hidden_layer_sizes=(256, 128, 64, 32),
            activation='relu',
            solver='adam',
            alpha=0.001,  # L2 regularization to reduce overfitting
            learning_rate_init=0.0001,  # Lower learning rate for better convergence
            max_iter=1000,  # More iterations
            random_state=random_state,
            early_stopping=True,
            validation_fraction=0.15,  # More validation data
            n_iter_no_change=20,  # More patience before stopping
            tol=1e-5,  # Stricter convergence criteria
            verbose=True
        )
        
        self.model.fit(X_train_scaled, y_train)
        
        print("\n✅ Training completed!")
        
        # Evaluate model
        print("\n📈 Evaluating model...")
        y_pred_train = self.model.predict(X_train_scaled)
        y_pred_test = self.model.predict(X_test_scaled)
        
        train_acc = accuracy_score(y_train, y_pred_train)
        test_acc = accuracy_score(y_test, y_pred_test)
        
        print(f"\n   Training Accuracy: {train_acc:.4f}")
        print(f"   Test Accuracy: {test_acc:.4f}")
        
        print("\n📊 Classification Report (Test Set):")
        print(classification_report(
            y_test, y_pred_test,
            target_names=self.label_encoder.classes_,
            digits=4
        ))
        
        print("\n🔍 Confusion Matrix:")
        cm = confusion_matrix(y_test, y_pred_test)
        print(cm)
        
        return X_train_scaled, X_test_scaled, y_train, y_test
    
    def save_model(self):
        """
        Save model, scaler, label encoder, and feature statistics
        """
        print("\n💾 Saving model artifacts...")
        
        # Save model
        model_path = self.model_dir / 'malicious_domain_model.pkl'
        with open(model_path, 'wb') as f:
            pickle.dump(self.model, f)
        print(f"   ✓ Model saved: {model_path}")
        
        # Save scaler
        scaler_path = self.model_dir / 'scaler.pkl'
        with open(scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)
        print(f"   ✓ Scaler saved: {scaler_path}")
        
        # Save label encoder
        encoder_path = self.model_dir / 'label_encoder.pkl'
        with open(encoder_path, 'wb') as f:
            pickle.dump(self.label_encoder, f)
        print(f"   ✓ Label encoder saved: {encoder_path}")
        
        # Save feature statistics (for fallback during inference)
        stats_path = self.model_dir / 'feature_stats.json'
        with open(stats_path, 'w') as f:
            json.dump(self.feature_stats, f, indent=2)
        print(f"   ✓ Feature statistics saved: {stats_path}")
        
        # Save feature names
        features_path = self.model_dir / 'feature_names.json'
        with open(features_path, 'w') as f:
            json.dump(self.feature_columns, f, indent=2)
        print(f"   ✓ Feature names saved: {features_path}")
        
        print("\n✨ All artifacts saved successfully!")


def main():
    """
    Main training pipeline
    """
    print("="*70)
    print("🚀 MALICIOUS DOMAIN DETECTION - NEURAL NETWORK TRAINING")
    print("="*70)
    
    # Initialize trainer
    data_path = '../All.csv'
    trainer = MaliciousDomainTrainer(data_path)
    
    # Load and prepare data
    X, y = trainer.load_and_prepare_data()
    
    # Train model
    trainer.train_model(X, y)
    
    # Save model
    trainer.save_model()
    
    print("\n" + "="*70)
    print("✅ TRAINING PIPELINE COMPLETED")
    print("="*70)
    print("\n📦 Ready for real-time inference!")
    print("   Use the Flask API to classify new URLs")


if __name__ == "__main__":
    main()
