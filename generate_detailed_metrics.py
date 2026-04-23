#!/usr/bin/env python3
"""
Generate detailed metrics table for ML model evaluation
Produces: Accuracy, Precision, Recall, F1, Support, ROC-AUC, and per-class metrics
"""

import pickle
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import (
    classification_report, 
    confusion_matrix, 
    accuracy_score,
    precision_recall_fscore_support,
    roc_auc_score,
    roc_curve,
    auc
)
from src.feature_extractor import FeatureExtractor
import warnings
warnings.filterwarnings('ignore')

class MetricsGenerator:
    def __init__(self):
        self.model_dir = Path('models')
        self.data_dir = Path('data')
        
    def load_models(self):
        """Load trained model and preprocessing objects"""
        print("🔄 Loading models...")
        with open(self.model_dir / 'malicious_domain_model.pkl', 'rb') as f:
            self.model = pickle.load(f)
        with open(self.model_dir / 'scaler.pkl', 'rb') as f:
            self.scaler = pickle.load(f)
        with open(self.model_dir / 'label_encoder.pkl', 'rb') as f:
            self.label_encoder = pickle.load(f)
        
        # Load feature stats for fallback
        import json
        with open(self.model_dir / 'feature_stats.json', 'r') as f:
            self.feature_stats = json.load(f)
        
        self.feature_extractor = FeatureExtractor()
        print("✅ Models loaded")
    
    def load_test_data(self):
        """Load test dataset"""
        print("\n📂 Loading test data...")
        import json
        
        with open(self.data_dir / 'user_reports.json', 'r') as f:
            data = json.load(f)
        
        domains = []
        labels = []
        
        for item in data:
            if 'domain' in item and 'label' in item:
                domains.append(item['domain'])
                labels.append(item['label'])
        
        print(f"✅ Loaded {len(domains)} samples")
        return domains, labels
    
    def prepare_features(self, domains):
        """Extract features for domains"""
        print(f"\n🔧 Extracting features for {len(domains)} domains...")
        X = []
        
        for i, domain in enumerate(domains):
            if (i + 1) % 5000 == 0:
                print(f"   Processed {i + 1}/{len(domains)}")
            
            features, _, _ = self.feature_extractor.extract_features(domain)
            
            # Handle NaN/inf values
            features = np.nan_to_num(features, nan=0.0, posinf=1e10, neginf=-1e10)
            features = np.clip(features, -1e10, 1e10)
            
            X.append(features)
        
        X = np.array(X)
        X_scaled = self.scaler.transform(X)
        
        print(f"✅ Features extracted: shape {X_scaled.shape}")
        return X_scaled
    
    def generate_metrics(self, X, y_true):
        """Generate comprehensive metrics table"""
        print("\n📊 Generating predictions...")
        
        y_pred = self.model.predict(X)
        y_pred_proba = self.model.predict_proba(X)
        
        # Overall accuracy
        overall_acc = accuracy_score(y_true, y_pred)
        
        # Per-class metrics
        precision, recall, f1, support = precision_recall_fscore_support(
            y_true, y_pred, average=None
        )
        
        # Macro averages
        macro_precision = np.mean(precision)
        macro_recall = np.mean(recall)
        macro_f1 = np.mean(f1)
        
        # Weighted averages
        weighted_precision = np.average(precision, weights=support)
        weighted_recall = np.average(recall, weights=support)
        weighted_f1 = np.average(f1, weights=support)
        
        # ROC-AUC for multi-class (one-vs-rest)
        y_true_encoded = self.label_encoder.transform(y_true)
        roc_auc_macro = roc_auc_score(y_true_encoded, y_pred_proba, multi_class='ovr', average='macro')
        roc_auc_weighted = roc_auc_score(y_true_encoded, y_pred_proba, multi_class='ovr', average='weighted')
        
        # Per-class ROC-AUC
        per_class_roc = {}
        for i, class_name in enumerate(self.label_encoder.classes_):
            y_binary = (y_true_encoded == i).astype(int)
            per_class_roc[class_name] = roc_auc_score(y_binary, y_pred_proba[:, i])
        
        return {
            'overall_accuracy': overall_acc,
            'macro_precision': macro_precision,
            'macro_recall': macro_recall,
            'macro_f1': macro_f1,
            'weighted_precision': weighted_precision,
            'weighted_recall': weighted_recall,
            'weighted_f1': weighted_f1,
            'roc_auc_macro': roc_auc_macro,
            'roc_auc_weighted': roc_auc_weighted,
            'per_class_metrics': {
                'class': self.label_encoder.classes_,
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'support': support,
                'roc_auc': per_class_roc
            },
            'y_pred': y_pred,
            'y_true': y_true_encoded
        }
    
    def print_comprehensive_table(self, metrics):
        """Print comprehensive metrics table"""
        
        print("\n" + "="*100)
        print("📈 COMPREHENSIVE MODEL EVALUATION METRICS")
        print("="*100)
        
        # Overall metrics
        print("\n🎯 OVERALL METRICS:")
        print("-" * 100)
        print(f"  Overall Accuracy:        {metrics['overall_accuracy']:.4f} ({metrics['overall_accuracy']*100:.2f}%)")
        print(f"  Macro Precision:         {metrics['macro_precision']:.4f}")
        print(f"  Macro Recall:            {metrics['macro_recall']:.4f}")
        print(f"  Macro F1-Score:          {metrics['macro_f1']:.4f}")
        print(f"  Weighted Precision:      {metrics['weighted_precision']:.4f}")
        print(f"  Weighted Recall:         {metrics['weighted_recall']:.4f}")
        print(f"  Weighted F1-Score:       {metrics['weighted_f1']:.4f}")
        print(f"  ROC-AUC (Macro):         {metrics['roc_auc_macro']:.4f}")
        print(f"  ROC-AUC (Weighted):      {metrics['roc_auc_weighted']:.4f}")
        
        # Per-class metrics table
        print("\n📊 PER-CLASS METRICS TABLE:")
        print("-" * 100)
        
        df_data = []
        for i, class_name in enumerate(metrics['per_class_metrics']['class']):
            df_data.append({
                'Class': class_name.upper(),
                'Precision': metrics['per_class_metrics']['precision'][i],
                'Recall': metrics['per_class_metrics']['recall'][i],
                'F1-Score': metrics['per_class_metrics']['f1'][i],
                'Support': int(metrics['per_class_metrics']['support'][i]),
                'ROC-AUC': metrics['per_class_metrics']['roc_auc'][class_name]
            })
        
        df = pd.DataFrame(df_data)
        print(df.to_string(index=False))
        
        # Summary statistics
        print("\n📋 SUMMARY STATISTICS:")
        print("-" * 100)
        total_support = int(metrics['per_class_metrics']['support'].sum())
        print(f"  Total Test Samples:      {total_support}")
        print(f"  Number of Classes:       {len(metrics['per_class_metrics']['class'])}")
        print(f"  Classes:                 {', '.join(metrics['per_class_metrics']['class'])}")
        
        print("\n" + "="*100)
        
        return df
    
    def generate_csv_table(self, metrics):
        """Generate CSV table for export"""
        
        df_data = []
        for i, class_name in enumerate(metrics['per_class_metrics']['class']):
            df_data.append({
                'Class': class_name.upper(),
                'Precision': f"{metrics['per_class_metrics']['precision'][i]:.4f}",
                'Recall': f"{metrics['per_class_metrics']['recall'][i]:.4f}",
                'F1-Score': f"{metrics['per_class_metrics']['f1'][i]:.4f}",
                'Support': int(metrics['per_class_metrics']['support'][i]),
                'ROC-AUC': f"{metrics['per_class_metrics']['roc_auc'][class_name]:.4f}"
            })
        
        df = pd.DataFrame(df_data)
        
        # Save to CSV
        csv_path = Path('visualizations') / 'model_metrics_table.csv'
        df.to_csv(csv_path, index=False)
        print(f"\n💾 Metrics table saved to: {csv_path}")
        
        # Also create overall metrics CSV
        overall_df = pd.DataFrame({
            'Metric': [
                'Overall Accuracy',
                'Macro Precision',
                'Macro Recall',
                'Macro F1-Score',
                'Weighted Precision',
                'Weighted Recall',
                'Weighted F1-Score',
                'ROC-AUC (Macro)',
                'ROC-AUC (Weighted)'
            ],
            'Score': [
                f"{metrics['overall_accuracy']:.4f}",
                f"{metrics['macro_precision']:.4f}",
                f"{metrics['macro_recall']:.4f}",
                f"{metrics['macro_f1']:.4f}",
                f"{metrics['weighted_precision']:.4f}",
                f"{metrics['weighted_recall']:.4f}",
                f"{metrics['weighted_f1']:.4f}",
                f"{metrics['roc_auc_macro']:.4f}",
                f"{metrics['roc_auc_weighted']:.4f}"
            ]
        })
        
        overall_csv_path = Path('visualizations') / 'overall_metrics.csv'
        overall_df.to_csv(overall_csv_path, index=False)
        print(f"💾 Overall metrics saved to: {overall_csv_path}")
        
        return df, overall_df
    
    def run(self):
        """Run complete metrics generation"""
        self.load_models()
        domains, labels = self.load_test_data()
        X = self.prepare_features(domains)
        
        print("\n⏳ Computing metrics...")
        metrics = self.generate_metrics(X, labels)
        
        self.print_comprehensive_table(metrics)
        self.generate_csv_table(metrics)
        
        print("\n✅ Metrics generation complete!")

if __name__ == '__main__':
    generator = MetricsGenerator()
    generator.run()
