# GitHub Codespaces Setup Guide

This guide will help you set up and run the Investment Thesis Validator in GitHub Codespaces.

## 🚀 Quick Start in GitHub Codespaces

### 1. Push to GitHub

```bash
# From your local machine
git add .
git commit -m "Initial commit: Investment Thesis Validator Module 1"
git remote add origin https://github.com/YOUR_USERNAME/thesis-validator.git
git push -u origin main
```

### 2. Create Codespace

1. Go to your GitHub repository
2. Click the **Code** button (green)
3. Select **Codespaces** tab
4. Click **Create codespace on main**

GitHub will automatically:
- Set up Python 3.11 environment
- Install all dependencies
- Configure VS Code extensions
- Set up pre-commit hooks

### 3. Configure API Key

Once your Codespace opens:

```bash
# Copy environment template
cp .env.example .env

# Edit the .env file
nano .env
```

Add your Anthropic API key:
```bash
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

Save and exit (Ctrl+X, then Y, then Enter)

### 4. Run the Example

```bash
python example_mode_a.py
```

## 📝 Setting Up Secrets in Codespaces

For better security, use Codespaces secrets instead of `.env` file:

### Option A: Repository Secret (Recommended)

1. Go to your repo → **Settings** → **Secrets and variables** → **Codespaces**
2. Click **New repository secret**
3. Name: `ANTHROPIC_API_KEY`
4. Value: Your API key
5. Click **Add secret**

The secret will be automatically available as an environment variable in all Codespaces.

### Option B: User Secret (For all your repos)

1. Go to your GitHub profile → **Settings**
2. Navigate to **Codespaces** (in left sidebar)
3. Under **Codespaces secrets**, click **New secret**
4. Name: `ANTHROPIC_API_KEY`
5. Value: Your API key
6. Select repository access
7. Click **Add secret**

## 🔧 Codespace Configuration

The `.devcontainer/devcontainer.json` is already configured with:

```json
{
  "name": "Thesis Validator Development",
  "image": "mcr.microsoft.com/devcontainers/python:3.11",
  "postCreateCommand": "pip install -r requirements-dev.txt && pre-commit install",
  "customizations": {
    "vscode": {
      "settings": {
        "python.defaultInterpreterPath": "/usr/local/bin/python",
        "python.linting.ruffEnabled": true,
        "python.formatting.provider": "black",
        "editor.formatOnSave": true
      },
      "extensions": [
        "ms-python.python",
        "ms-python.black-formatter",
        "charliermarsh.ruff",
        "ms-python.mypy-type-checker"
      ]
    }
  }
}
```

## 🧪 Testing in Codespaces

```bash
# Run tests
pytest

# With coverage
pytest --cov=thesis_validator --cov-report=html

# View coverage report
python -m http.server 8000 --directory htmlcov
# Then click "Open in Browser" when VS Code shows the port notification
```

## 🛠️ Development Workflow in Codespaces

### Initial Setup

```bash
# Already done by devcontainer, but if needed:
pip install -r requirements-dev.txt
pre-commit install
```

### Code Quality Checks

```bash
# Format code
make format

# Lint
make lint

# Type check
make type-check

# All checks
make format lint type-check test
```

### Running Analysis

```bash
# Run example
python example_mode_a.py

# Or use module directly
python -m thesis_validator.module1 \
    "https://example.com/article1" \
    "https://example.com/article2"

# Interactive Python
python
>>> from thesis_validator.core.models import Document
>>> from thesis_validator.module1 import analyze_document_independence
>>> # ... your code
```

## 📦 Installing Additional Dependencies

If you need to add more packages:

```bash
# Add to requirements.txt
echo "new-package>=1.0.0" >> requirements.txt

# Install
pip install -r requirements.txt

# For dev dependencies
echo "new-dev-package>=1.0.0" >> requirements-dev.txt
pip install -r requirements-dev.txt
```

## 🔄 Keeping Codespace Updated

```bash
# Pull latest changes
git pull origin main

# Reinstall dependencies if requirements changed
pip install -r requirements-dev.txt
```

## 💾 Persisting Your Work

### Saving Changes

```bash
git add .
git commit -m "Your commit message"
git push origin main
```

### Creating Branches

```bash
git checkout -b feature/my-new-feature
# Make changes
git add .
git commit -m "Add new feature"
git push origin feature/my-new-feature
```

Then create a Pull Request on GitHub.

## 🐛 Troubleshooting

### API Key Not Found

If you get `ConfigurationError: anthropic_api_key field required`:

1. Check `.env` file exists: `ls -la .env`
2. Check it has the key: `cat .env | grep ANTHROPIC`
3. Or check Codespace secrets are set (see above)

### Port Forwarding Issues

If running web servers (for coverage reports, etc.):

1. VS Code will automatically detect ports
2. Click "Open in Browser" in the notification
3. Or go to **Ports** tab and forward manually

### Slow Performance

Codespaces can be slow for heavy operations:

1. Reduce `max_chain_depth` to 1 or 0
2. Reduce `sources_per_level` to 3
3. Enable caching: `ENABLE_PERSISTENT_CACHE=true` in `.env`

### Pre-commit Hooks Failing

```bash
# Run manually to see errors
pre-commit run --all-files

# Skip hooks if needed (not recommended)
git commit --no-verify -m "message"
```

## 🎯 Using Codespaces for Real Analysis

### Example Workflow

```bash
# 1. Create analysis script
cat > my_analysis.py << 'EOF'
from thesis_validator.core.models import Document
from thesis_validator.module1 import analyze_document_independence

documents = [
    Document(url="https://www.reuters.com/..."),
    Document(url="https://www.ft.com/..."),
]

report = analyze_document_independence(
    documents=documents,
    thesis="My investment thesis"
)

print(report.summary())
report.to_json("report.json")
EOF

# 2. Run analysis
python my_analysis.py

# 3. View results
cat report.json

# 4. Download results (using VS Code)
# Right-click on report.json → Download
```

## 🔐 Security Best Practices

1. **Never commit `.env` file** - Already in `.gitignore`
2. **Use Codespaces secrets** for API keys
3. **Don't print API keys** in logs or outputs
4. **Rotate keys** if accidentally exposed
5. **Use repository secrets** for team projects

## 📊 Monitoring Usage

### Codespaces Hours

- Check usage: GitHub → Settings → Billing → Codespaces
- Free tier: 120 core hours/month (60 hours on 2-core machine)
- Stop Codespace when not in use to save hours

### Anthropic API Costs

- Monitor at: https://console.anthropic.com/
- Set usage limits in Anthropic dashboard
- Use caching to minimize API calls

## 🎓 Tips for Codespaces

1. **Stop when done**: Codespaces → ⋮ → Stop codespace
2. **Use dotfiles**: Add `.bashrc`, `.vimrc` etc. to your dotfiles repo
3. **Rebuild container**: If devcontainer.json changes, rebuild
4. **Prebuilds**: Enable for faster startup (Settings → Codespaces)
5. **VS Code Desktop**: Can connect to Codespace from desktop VS Code

## 🚦 CI/CD with GitHub Actions

The repository includes GitHub Actions workflow (`.github/workflows/tests.yml`) that runs on every push:

- Linting (ruff)
- Type checking (mypy)
- Tests (pytest)
- Coverage reporting

View results in the **Actions** tab of your repository.

## 📚 Additional Resources

- [GitHub Codespaces Docs](https://docs.github.com/en/codespaces)
- [Dev Container Spec](https://containers.dev/)
- [VS Code Remote Development](https://code.visualstudio.com/docs/remote/remote-overview)

## ✅ Verification Checklist

After setting up your Codespace:

- [ ] Codespace created and running
- [ ] Python 3.11 installed: `python --version`
- [ ] Dependencies installed: `pip list | grep anthropic`
- [ ] API key configured: `echo $ANTHROPIC_API_KEY` (should show your key)
- [ ] Tests pass: `pytest`
- [ ] Example runs: `python example_mode_a.py`

---

**You're ready to start analyzing investment theses in the cloud!** 🎉
