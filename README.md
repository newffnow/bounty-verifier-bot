# 🤖 Bounty Verification Bot

Automated verification system for GitHub bounty claims. Saves hours of manual checking by automatically verifying star counts, follow status, wallet existence, and article submissions.

## Features

- ✅ **Star Verification** - Confirms user has starred required repositories
- ✅ **Follow Verification** - Checks if user follows target accounts (e.g., @Scottcjn)
- ✅ **Wallet Verification** - Validates RustChain wallet existence via node API
- ✅ **Article Verification** - Checks dev.to/Medium articles for word count and quality
- ✅ **Duplicate Detection** - Prevents multiple claims on same bounty
- ✅ **Automated Comments** - Posts verification results directly to GitHub issues

## Installation

### Local Testing

```bash
# Clone the repository
git clone https://github.com/newffnow/bounty-verifier-bot.git
cd bounty-verifier-bot

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export GITHUB_TOKEN='your_github_token'

# Run tests
python bounty_verifier.py
```

### GitHub Actions Deployment

1. Copy `.github/workflows/verify-claims.yml` to your repository
2. Ensure `GITHUB_TOKEN` secret is available (automatically provided by GitHub Actions)
3. The bot will automatically run on any issue comment containing `/claim` or `/submit`

## Usage

### For Bounty Claimants

When submitting a bounty claim, include the following information in your comment:

```markdown
/claim

**Miner ID:** newffnow-github
**Article:** https://dev.to/yourusername/your-article
**GitHub:** @yourusername
```

### For Repository Maintainers

The bot will automatically:
1. Detect claim comments (containing `/claim` or `/submit`)
2. Run all verification checks
3. Post results as a comment
4. Upload detailed results as an artifact

### Verification Scoring

| Check | Points | Description |
|-------|--------|-------------|
| Duplicate Check | 20 | Ensures no previous claims |
| Star Verification | 20 | Confirms repo star |
| Follow Verification | 10 | Confirms following target |
| Wallet Verification | 20 | Validates RustChain wallet |
| Article Verification | 30 | Checks article quality |
| **Total** | **100** | **Need 80+ to pass** |

## API Endpoints Used

- **GitHub API**: `https://api.github.com`
- **RustChain Wallet API**: `https://rustchain.org/wallet/balance?miner_id={id}`
- **Dev.to API**: `https://dev.to/api/articles`
- **Medium RSS**: Via rss2json.com

## Configuration

Edit `bounty_verifier.py` to customize:

```python
# Minimum word count for articles
MIN_WORD_COUNT = 500

# Required following target
FOLLOWING_TARGET = 'Scottcjn'

# Minimum score to pass (0-100)
MIN_PASSING_SCORE = 80
```

## Example Output

```json
{
  "timestamp": "2026-03-18T03:15:00.000Z",
  "claimant": "newffnow",
  "issue": "https://github.com/Scottcjn/rustchain-bounties/issues/747",
  "verifications": {
    "duplicate_check": {
      "passed": true,
      "details": "No previous claims",
      "points": 20
    },
    "star_verification": {
      "passed": true,
      "details": "User has starred: true, Total stars: 142",
      "points": 20
    },
    "follow_verification": {
      "passed": true,
      "details": "Following @Scottcjn: true",
      "points": 10
    },
    "wallet_verification": {
      "passed": true,
      "details": "Wallet exists: true, Balance: 167.5 RTC",
      "points": 20
    },
    "article_verification": {
      "passed": true,
      "details": "Title: My RustChain Journey, Word count: 756",
      "points": 30
    }
  },
  "passed": true,
  "score": 100,
  "max_score": 100
}
```

## Development

### Running Tests

```bash
python -m pytest tests/
```

### Adding New Verification Checks

1. Create a new method in `BountyVerifier` class
2. Add it to the `full_verification` method
3. Update the scoring table in README

## License

MIT License - Feel free to use and modify for your bounty programs!

## Author

Created by @newffnow for the RustChain bounty program.

## Support

For issues or questions, open an issue on GitHub or contact @Scottcjn.
