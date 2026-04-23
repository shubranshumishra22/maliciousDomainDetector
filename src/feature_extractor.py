"""
Feature Extraction Module with Intelligent Fallback Logic
Handles missing or unavailable features during real-time URL classification
"""

import re
import math
import numpy as np
from urllib.parse import urlparse, parse_qs
from collections import Counter


class FeatureExtractor:
    """
    Extract ~80 features from URLs with smart fallback for missing components
    """
    
    def __init__(self, training_stats=None):
        """
        Initialize with optional training statistics for fallback values
        
        Args:
            training_stats: Dictionary containing mean/median values from training data
        """
        self.training_stats = training_stats or {}
        self.feature_names = []
        self.feature_availability = {}
        
    def extract_features(self, url):
        """
        Extract all features from URL with intelligent fallback handling
        
        Returns:
            features: List of 80 feature values
            availability: Dictionary tracking which features were computed vs inferred
            completeness_score: Percentage of features directly computed (0-1)
        """
        self.feature_availability = {}
        features = []
        
        # Parse URL
        parsed = urlparse(url)
        
        # Extract components (with None checks)
        domain = parsed.netloc or ""
        path = parsed.path or ""
        query = parsed.query or ""
        
        # Split tokens
        domain_tokens = self._tokenize(domain, ['.'])
        path_tokens = self._tokenize(path, ['/'])
        
        # Get filename and extension from path
        filename, file_ext = self._extract_filename_and_extension(path)
        
        # Feature 1: Query Length
        features.append(self._safe_feature(len(query), 'Querylength', len(query) > 0))
        
        # Feature 2-3: Token counts
        features.append(self._safe_feature(len(domain_tokens), 'domain_token_count', len(domain_tokens) > 0))
        features.append(self._safe_feature(len(path_tokens), 'path_token_count', len(path_tokens) > 0))
        
        # Feature 4-5: Average token lengths
        avg_domain_token = self._avg_token_length(domain_tokens)
        features.append(self._safe_feature(avg_domain_token, 'avgdomaintokenlen', len(domain_tokens) > 0))
        
        long_domain_token = max([len(t) for t in domain_tokens]) if domain_tokens else 0
        features.append(self._safe_feature(long_domain_token, 'longdomaintokenlen', len(domain_tokens) > 0))
        
        # Feature 6: Average path token length
        avg_path_token = self._avg_token_length(path_tokens)
        features.append(self._safe_feature(avg_path_token, 'avgpathtokenlen', len(path_tokens) > 0))
        
        # Feature 7: TLD length
        tld_len = len(domain_tokens[-1]) if domain_tokens else 0
        features.append(self._safe_feature(tld_len, 'tld', len(domain_tokens) > 0))
        
        # Feature 8-9: Character composition
        vowel_count = self._count_vowels(url)
        features.append(self._safe_feature(vowel_count, 'charcompvowels', True))
        
        ace_count = self._count_alphanumeric(url)
        features.append(self._safe_feature(ace_count, 'charcompace', True))
        
        # Feature 10-14: Letter diversity (ldl)
        features.append(self._safe_feature(self._letter_diversity(url), 'ldl_url', True))
        features.append(self._safe_feature(self._letter_diversity(domain), 'ldl_domain', len(domain) > 0))
        features.append(self._safe_feature(self._letter_diversity(path), 'ldl_path', len(path) > 0))
        features.append(self._safe_feature(self._letter_diversity(filename), 'ldl_filename', len(filename) > 0))
        features.append(self._safe_feature(self._letter_diversity(query), 'ldl_getArg', len(query) > 0))
        
        # Feature 15-19: Digit diversity (dld)
        features.append(self._safe_feature(self._digit_diversity(url), 'dld_url', True))
        features.append(self._safe_feature(self._digit_diversity(domain), 'dld_domain', len(domain) > 0))
        features.append(self._safe_feature(self._digit_diversity(path), 'dld_path', len(path) > 0))
        features.append(self._safe_feature(self._digit_diversity(filename), 'dld_filename', len(filename) > 0))
        features.append(self._safe_feature(self._digit_diversity(query), 'dld_getArg', len(query) > 0))
        
        # Feature 20-26: Lengths
        features.append(self._safe_feature(len(url), 'urlLen', True))
        features.append(self._safe_feature(len(domain), 'domainlength', True))
        features.append(self._safe_feature(len(path), 'pathLength', len(path) > 0))
        
        # subDirLen - length of path excluding filename
        sub_dir = path[:path.rfind('/')] if '/' in path else ""
        features.append(self._safe_feature(len(sub_dir), 'subDirLen', len(path) > 0))
        
        features.append(self._safe_feature(len(filename), 'fileNameLen', len(filename) > 0))
        features.append(self._safe_feature(len(file_ext), 'this.fileExtLen', len(file_ext) > 0))
        features.append(self._safe_feature(len(query), 'ArgLen', len(query) > 0))
        
        # Feature 27-32: Ratios (with zero-division protection)
        features.append(self._safe_ratio(len(path), len(url), 'pathurlRatio'))
        features.append(self._safe_ratio(len(query), len(url), 'ArgUrlRatio'))
        features.append(self._safe_ratio(len(query), len(domain), 'argDomanRatio'))
        features.append(self._safe_ratio(len(domain), len(url), 'domainUrlRatio'))
        features.append(self._safe_ratio(len(path), len(domain), 'pathDomainRatio'))
        features.append(self._safe_ratio(len(query), len(path), 'argPathRatio'))
        
        # Feature 33: Executable flag
        executable = 1 if file_ext.lower() in ['.exe', '.bat', '.sh', '.cmd', '.com'] else 0
        features.append(self._safe_feature(executable, 'executable', len(file_ext) > 0))
        
        # Feature 34: Is port 80
        port = parsed.port
        is_port_80 = 1 if port == 80 else (-1 if port is None else 0)
        features.append(self._safe_feature(is_port_80, 'isPortEighty', True))
        
        # Feature 35: Number of dots
        dot_count = url.count('.')
        features.append(self._safe_feature(dot_count, 'NumberofDotsinURL', True))
        
        # Feature 36: Is IP address
        is_ip = 1 if self._is_ip_address(domain) else -1
        features.append(self._safe_feature(is_ip, 'ISIpAddressInDomainName', True))
        
        # Feature 37: Character continuity rate
        continuity = self._character_continuity(url)
        features.append(self._safe_feature(continuity, 'CharacterContinuityRate', True))
        
        # Feature 38: Longest variable value
        longest_var = self._longest_query_value(query)
        features.append(self._safe_feature(longest_var, 'LongestVariableValue', len(query) > 0))
        
        # Feature 39-44: Digit counts
        features.append(self._safe_feature(self._count_digits(url), 'URL_DigitCount', True))
        features.append(self._safe_feature(self._count_digits(domain), 'host_DigitCount', True))
        features.append(self._safe_feature(self._count_digits(path), 'Directory_DigitCount', len(path) > 0))
        features.append(self._safe_feature(self._count_digits(filename), 'File_name_DigitCount', len(filename) > 0))
        features.append(self._safe_feature(self._count_digits(file_ext), 'Extension_DigitCount', len(file_ext) > 0))
        features.append(self._safe_feature(self._count_digits(query), 'Query_DigitCount', len(query) > 0))
        
        # Feature 45-50: Letter counts
        features.append(self._safe_feature(self._count_letters(url), 'URL_Letter_Count', True))
        features.append(self._safe_feature(self._count_letters(domain), 'host_letter_count', True))
        features.append(self._safe_feature(self._count_letters(path), 'Directory_LetterCount', len(path) > 0))
        features.append(self._safe_feature(self._count_letters(filename), 'Filename_LetterCount', len(filename) > 0))
        features.append(self._safe_feature(self._count_letters(file_ext), 'Extension_LetterCount', len(file_ext) > 0))
        features.append(self._safe_feature(self._count_letters(query), 'Query_LetterCount', len(query) > 0))
        
        # Feature 51-55: Longest word lengths
        features.append(self._safe_feature(max([len(t) for t in path_tokens]) if path_tokens else 0, 
                                          'LongestPathTokenLength', len(path_tokens) > 0))
        features.append(self._safe_feature(max([len(t) for t in domain_tokens]) if domain_tokens else 0,
                                          'Domain_LongestWordLength', len(domain_tokens) > 0))
        features.append(self._safe_feature(max([len(t) for t in path_tokens]) if path_tokens else 0,
                                          'Path_LongestWordLength', len(path_tokens) > 0))
        
        sub_dir_tokens = self._tokenize(sub_dir, ['/'])
        features.append(self._safe_feature(max([len(t) for t in sub_dir_tokens]) if sub_dir_tokens else 0,
                                          'sub-Directory_LongestWordLength', len(sub_dir_tokens) > 0))
        
        query_tokens = self._tokenize(query, ['&', '='])
        features.append(self._safe_feature(max([len(t) for t in query_tokens]) if query_tokens else 0,
                                          'Arguments_LongestWordLength', len(query_tokens) > 0))
        
        # Feature 56: Sensitive words
        sensitive = self._count_sensitive_words(url)
        features.append(self._safe_feature(sensitive, 'URL_sensitiveWord', True))
        
        # Feature 57: Query variable count
        query_vars = len(parse_qs(query))
        features.append(self._safe_feature(query_vars, 'URLQueries_variable', len(query) > 0))
        
        # Feature 58-61: Special character counts
        features.append(self._safe_feature(self._count_special_chars(url), 'spcharUrl', True))
        features.append(self._safe_feature(domain.count('.'), 'delimeter_Domain', True))
        features.append(self._safe_feature(path.count('/'), 'delimeter_path', len(path) > 0))
        features.append(self._safe_feature(url.count('.') + url.count('/'), 'delimeter_Count', True))
        
        # Feature 62-67: Number rates (digit ratio)
        features.append(self._safe_ratio(self._count_digits(url), len(url), 'NumberRate_URL'))
        features.append(self._safe_ratio(self._count_digits(domain), len(domain), 'NumberRate_Domain'))
        features.append(self._safe_ratio(self._count_digits(path), len(path), 'NumberRate_DirectoryName'))
        features.append(self._safe_ratio(self._count_digits(filename), len(filename), 'NumberRate_FileName'))
        features.append(self._safe_ratio(self._count_digits(file_ext), len(file_ext), 'NumberRate_Extension'))
        features.append(self._safe_ratio(self._count_digits(query), len(query), 'NumberRate_AfterPath'))
        
        # Feature 68-73: Symbol counts
        features.append(self._safe_feature(self._count_symbols(url), 'SymbolCount_URL', True))
        features.append(self._safe_feature(self._count_symbols(domain), 'SymbolCount_Domain', True))
        features.append(self._safe_feature(self._count_symbols(path), 'SymbolCount_Directoryname', len(path) > 0))
        features.append(self._safe_feature(self._count_symbols(filename), 'SymbolCount_FileName', len(filename) > 0))
        features.append(self._safe_feature(self._count_symbols(file_ext), 'SymbolCount_Extension', len(file_ext) > 0))
        features.append(self._safe_feature(self._count_symbols(query), 'SymbolCount_Afterpath', len(query) > 0))
        
        # Feature 74-79: Entropy calculations (critical for phishing detection)
        features.append(self._safe_entropy(url, 'Entropy_URL'))
        features.append(self._safe_entropy(domain, 'Entropy_Domain'))
        features.append(self._safe_entropy(path, 'Entropy_DirectoryName'))
        features.append(self._safe_entropy(filename, 'Entropy_Filename'))
        features.append(self._safe_entropy(file_ext, 'Entropy_Extension'))
        features.append(self._safe_entropy(query, 'Entropy_Afterpath'))
        
        # Calculate completeness score
        total_features = len(features)
        computed_features = sum(1 for v in self.feature_availability.values() if v)
        completeness_score = computed_features / total_features if total_features > 0 else 0
        
        return features, self.feature_availability, completeness_score
    
    def _safe_feature(self, value, feature_name, is_available):
        """
        Safely return feature value with fallback logic
        
        Args:
            value: Computed feature value
            feature_name: Name of feature
            is_available: Whether this feature could be computed from URL
        
        Returns:
            Feature value (original or fallback)
        """
        self.feature_availability[feature_name] = is_available
        
        if not is_available:
            # Use training mean as fallback
            fallback = self.training_stats.get(feature_name, 0)
            return fallback
        
        return value
    
    def _safe_ratio(self, numerator, denominator, feature_name):
        """
        Safely compute ratio with zero-division protection
        """
        is_available = denominator > 0
        
        if not is_available or denominator == 0:
            fallback = self.training_stats.get(feature_name, 0)
            self.feature_availability[feature_name] = False
            return fallback
        
        self.feature_availability[feature_name] = True
        return numerator / denominator
    
    def _safe_entropy(self, text, feature_name):
        """
        Calculate Shannon entropy with fallback for empty strings
        """
        if not text or len(text) == 0:
            self.feature_availability[feature_name] = False
            return self.training_stats.get(feature_name, 0)
        
        self.feature_availability[feature_name] = True
        
        # Calculate Shannon entropy
        freq = Counter(text)
        total = len(text)
        entropy = -sum((count/total) * math.log2(count/total) for count in freq.values())
        
        return entropy
    
    # Helper methods
    def _tokenize(self, text, delimiters):
        """Split text by multiple delimiters"""
        if not text:
            return []
        
        pattern = '|'.join(map(re.escape, delimiters))
        tokens = [t for t in re.split(pattern, text) if t]
        return tokens
    
    def _extract_filename_and_extension(self, path):
        """Extract filename and extension from path"""
        if not path or '/' not in path:
            return "", ""
        
        filename_with_ext = path.split('/')[-1]
        
        if '.' in filename_with_ext:
            parts = filename_with_ext.rsplit('.', 1)
            return parts[0], '.' + parts[1]
        
        return filename_with_ext, ""
    
    def _avg_token_length(self, tokens):
        """Average length of tokens"""
        if not tokens:
            return 0
        return sum(len(t) for t in tokens) / len(tokens)
    
    def _count_vowels(self, text):
        """Count vowels in text"""
        return sum(1 for c in text.lower() if c in 'aeiou')
    
    def _count_alphanumeric(self, text):
        """Count alphanumeric characters"""
        return sum(1 for c in text if c.isalnum())
    
    def _letter_diversity(self, text):
        """Unique letter count"""
        if not text:
            return 0
        letters = [c for c in text.lower() if c.isalpha()]
        return len(set(letters)) if letters else 0
    
    def _digit_diversity(self, text):
        """Unique digit count"""
        if not text:
            return 0
        digits = [c for c in text if c.isdigit()]
        return len(set(digits)) if digits else 0
    
    def _is_ip_address(self, domain):
        """Check if domain is an IP address"""
        ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        return bool(re.match(ip_pattern, domain))
    
    def _character_continuity(self, text):
        """Calculate character continuity rate"""
        if len(text) < 2:
            return 0
        
        continuous = sum(1 for i in range(len(text)-1) if text[i] == text[i+1])
        return continuous / (len(text) - 1)
    
    def _longest_query_value(self, query):
        """Find longest query parameter value"""
        if not query:
            return -1
        
        try:
            params = parse_qs(query)
            if not params:
                return -1
            
            max_len = max(len(v[0]) for v in params.values() if v)
            return max_len
        except:
            return -1
    
    def _count_digits(self, text):
        """Count digit characters"""
        return sum(1 for c in text if c.isdigit())
    
    def _count_letters(self, text):
        """Count letter characters"""
        return sum(1 for c in text if c.isalpha())
    
    def _count_sensitive_words(self, text):
        """Count security-sensitive keywords"""
        sensitive_words = ['login', 'signin', 'account', 'verify', 'secure', 'banking', 
                          'update', 'confirm', 'password', 'admin', 'paypal', 'ebay']
        text_lower = text.lower()
        return sum(1 for word in sensitive_words if word in text_lower)
    
    def _count_special_chars(self, text):
        """Count special characters (not alphanumeric)"""
        return sum(1 for c in text if not c.isalnum())
    
    def _count_symbols(self, text):
        """Count symbol characters (punctuation, special chars)"""
        symbols = ['!', '@', '#', '$', '%', '^', '&', '*', '(', ')', '-', '_', '+', '=', 
                  '{', '}', '[', ']', '|', '\\', ':', ';', '"', "'", '<', '>', ',', '?']
        return sum(1 for c in text if c in symbols)


def test_feature_extractor():
    """Test the feature extractor with sample URLs"""
    
    extractor = FeatureExtractor()
    
    test_urls = [
        "https://www.google.com/search?q=test",
        "http://192.168.1.1/admin/login.php?user=admin&pass=1234",
        "https://secure-paypal-verify.com/update/account",
        "http://short.ly/abc"
    ]
    
    for url in test_urls:
        features, availability, completeness = extractor.extract_features(url)
        print(f"\n{'='*60}")
        print(f"URL: {url}")
        print(f"Features extracted: {len(features)}")
        print(f"Completeness score: {completeness:.2%}")
        print(f"Sample features: {features[:10]}")
        
        # Show unavailable features
        unavailable = [k for k, v in availability.items() if not v]
        if unavailable:
            print(f"Unavailable features ({len(unavailable)}): {unavailable[:5]}...")


if __name__ == "__main__":
    test_feature_extractor()
