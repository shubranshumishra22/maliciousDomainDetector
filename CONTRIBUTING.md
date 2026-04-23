# Contributing to ProMajor-ML

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing to the project.

## 📋 Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Focus on the code, not the person
- Help others learn and grow

## 🚀 Getting Started

### 1. Fork & Clone
```bash
git clone https://github.com/your-username/ProMajor-ML.git
cd ProMajor-ML
```

### 2. Set Up Environment
```bash
# Python setup
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Node.js setup
npm install
```

### 3. Create Feature Branch
```bash
git checkout -b feature/your-feature-name
```

## 📝 Development Guidelines

### Code Style
- **Python**: Follow [PEP 8](https://pep8.org/)
- **JavaScript**: Use 2-space indentation
- **Commit messages**: Use clear, descriptive messages
  ```
  feat: Add feature description
  fix: Fix bug description
  docs: Documentation updates
  ```

### Testing
Before submitting a PR, ensure:
- [ ] Code follows project style guidelines
- [ ] All existing tests pass
- [ ] New features include tests/examples
- [ ] Documentation is updated

### Python Development
```bash
# Format code
pip install black
black src/

# Lint
pip install pylint
pylint src/

# Test
pip install pytest
pytest tests/
```

## 🔄 Submitting Changes

### Pull Request Process
1. **Create a feature branch** from `main`
2. **Commit changes** with descriptive messages
3. **Push to your fork**
4. **Create a Pull Request** with:
   - Clear description of changes
   - Reference to related issues (if any)
   - Screenshots/examples (if applicable)
5. **Respond to review feedback**

### PR Description Template
```markdown
## Description
Brief description of the changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Performance improvement

## Changes Made
- Change 1
- Change 2

## Testing
How was this tested?

## Checklist
- [ ] Code follows project style
- [ ] Documentation updated
- [ ] No breaking changes
```

## 🐛 Reporting Issues

### Security Issues
Please email instead of using issues tracker for security vulnerabilities.

### Bug Reports
Include:
- Clear title and description
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Relevant logs/error messages

### Feature Requests
Include:
- Clear description of desired feature
- Use cases/examples
- Why it would be useful
- Possible implementation approach

## 📚 Documentation

### Contributing to Docs
- Update README.md for user-facing changes
- Add docstrings to new Python functions
- Include code examples for new features
- Update SETUP_GUIDE.md if setup changes

### Docstring Format
```python
def extract_features(url):
    """
    Extract all features from URL with intelligent fallback handling.
    
    Args:
        url (str): The URL to extract features from
        
    Returns:
        tuple: (features list, availability dict, completeness score)
        
    Example:
        >>> features, avail, score = extract_features("https://example.com")
        >>> len(features)
        80
    """
```

## 🎯 Areas for Contribution

### Code
- [ ] Performance optimizations
- [ ] Bug fixes
- [ ] New feature implementations
- [ ] Refactoring and cleanup

### Documentation
- [ ] Improve README
- [ ] Add more examples
- [ ] Create tutorials
- [ ] Fix typos/clarifications

### Testing
- [ ] Add unit tests
- [ ] Add integration tests
- [ ] Improve test coverage
- [ ] Test edge cases

### DevOps
- [ ] CI/CD improvements
- [ ] Docker setup
- [ ] Deployment guides
- [ ] Performance benchmarking

## 🔐 Security

### Reporting Security Issues
Do not open public issues for security vulnerabilities. Email privately with:
- Description of vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if available)

### Security Best Practices
- Never commit `.env` files or API keys
- Use `.env.example` for template
- Sanitize user inputs
- Keep dependencies updated

## ✅ Before Pushing

Run this checklist:

```bash
# 1. Ensure all changes are committed
git status

# 2. Update requirements.txt if needed
pip freeze > requirements.txt

# 3. Run tests
pytest tests/ -v

# 4. Lint Python code
pylint src/**/*.py

# 5. Format code
black src/

# 6. Update documentation
# - Update README.md if needed
# - Update docstrings
# - Add changelog entry

# 7. Final checks
git log --oneline -5
git diff main..HEAD
```

## 📖 Useful Resources

- [Project README](README.md)
- [Setup Guide](SETUP_GUIDE.md)
- [PEP 8 Style Guide](https://pep8.org/)
- [Git Workflow](https://guides.github.com/introduction/flow/)

## 🎓 Project Architecture

```
ML Pipeline: train_model.py
    ↓
Feature Extraction: feature_extractor.py (80+ features)
    ↓
Flask API: app.py (REST endpoints)
    ↓
Threat Detection: threat-detection/app.py (ML + LLM + Blockchain)
```

## 📞 Questions?

- Open an issue with the `question` label
- Check existing issues/discussions
- Review SETUP_GUIDE.md
- Check inline code documentation

## 🙏 Thank You!

Your contributions help make ProMajor-ML better for everyone. We appreciate your effort!

---

**Happy Contributing! 🚀**
