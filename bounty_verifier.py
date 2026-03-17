#!/usr/bin/env python3
"""
Bounty Verification Bot - Auto-verify GitHub bounty claims
Verifies: Star count, Follow status, Wallet existence, Article/URL validity
"""

import os
import json
import requests
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# Configuration
GITHUB_TOKEN = os.environ.get('GITHUB_TOKEN')
if not GITHUB_TOKEN:
    raise ValueError("GITHUB_TOKEN environment variable is required")
RUSTCHAIN_WALLET_API = 'https://rustchain.org/wallet/balance'
DEV_TO_API = 'https://dev.to/api/articles/me/published'
MEDIUM_API = 'https://api.rss2json.com/v1/api.json'

class BountyVerifier:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'token {GITHUB_TOKEN}',
            'Accept': 'application/vnd.github.v3+json'
        })
    
    def verify_star_count(self, username: str, repo: str, min_stars: int = 0) -> Tuple[bool, int]:
        """Verify user has starred the required repository"""
        try:
            url = f'https://api.github.com/repos/{repo}/stargazers'
            response = self.session.get(url, params={'per_page': 100})
            response.raise_for_status()
            
            stargazers = response.json()
            has_starred = any(user.get('login') == username for user in stargazers)
            
            # Get total star count
            repo_url = f'https://api.github.com/repos/{repo}'
            repo_resp = self.session.get(repo_url)
            repo_data = repo_resp.json() if repo_resp.status_code == 200 else {}
            total_stars = repo_data.get('stargazers_count', 0)
            
            return has_starred, total_stars
        except Exception as e:
            return False, 0
    
    def verify_follow_status(self, follower: str, following: str) -> bool:
        """Verify user is following the target account"""
        try:
            url = f'https://api.github.com/users/{follower}/following/{following}'
            response = self.session.get(url)
            return response.status_code == 204  # 204 = following, 404 = not following
        except Exception as e:
            return False
    
    def verify_wallet_existence(self, miner_id: str) -> Tuple[bool, float]:
        """Verify RustChain wallet exists and has balance"""
        try:
            url = f'{RUSTCHAIN_WALLET_API}?miner_id={miner_id}'
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            balance = data.get('amount_rtc', 0)
            exists = balance >= 0  # Wallet exists even with 0 balance
            
            return exists, balance
        except Exception as e:
            return False, 0
    
    def verify_devto_article(self, username: str, min_word_count: int = 500) -> Tuple[bool, int, str]:
        """Verify dev.to article exists and meets quality standards"""
        try:
            url = f'https://dev.to/api/articles?username={username}&per_page=5'
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            articles = response.json()
            if not articles:
                return False, 0, "No articles found"
            
            # Check most recent article
            latest = articles[0]
            word_count = len(latest.get('body_markdown', '').split())
            title = latest.get('title', 'Untitled')
            
            meets_requirements = word_count >= min_word_count
            return meets_requirements, word_count, title
        except Exception as e:
            return False, 0, str(e)
    
    def verify_medium_article(self, medium_url: str, min_word_count: int = 500) -> Tuple[bool, int]:
        """Verify Medium article via RSS"""
        try:
            # Extract username from URL
            parts = medium_url.split('/')
            username = parts[3] if len(parts) > 3 else None
            
            if not username:
                return False, 0
            
            rss_url = f'https://medium.com/feed/@{username}'
            response = requests.get(MEDIUM_API, params={'rss_url': rss_url}, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            items = data.get('items', [])
            
            if not items:
                return False, 0
            
            # Check most recent article
            latest = items[0]
            word_count = len(latest.get('description', '').split())
            
            return word_count >= min_word_count, word_count
        except Exception as e:
            return False, 0
    
    def check_duplicate_claims(self, issue_url: str, claimant: str) -> bool:
        """Check if this user has already claimed this bounty"""
        try:
            # Parse issue number from URL
            issue_parts = issue_url.rstrip('/').split('/')
            issue_number = issue_parts[-1]
            repo = '/'.join(issue_parts[-4:-2])
            
            # Get comments on this issue
            comments_url = f'https://api.github.com/repos/{repo}/issues/{issue_number}/comments'
            response = self.session.get(comments_url, params={'per_page': 100})
            response.raise_for_status()
            
            comments = response.json()
            
            # Check for previous claims by this user
            for comment in comments:
                if comment.get('user', {}).get('login') == claimant:
                    body = comment.get('body', '').lower()
                    if 'claim' in body or 'submit' in body or 'completed' in body:
                        return True  # Duplicate claim found
            
            return False
        except Exception as e:
            return False
    
    def full_verification(self, claim_data: Dict) -> Dict:
        """Run full verification on a bounty claim"""
        results = {
            'timestamp': datetime.utcnow().isoformat(),
            'claimant': claim_data.get('username'),
            'issue': claim_data.get('issue_url'),
            'verifications': {},
            'passed': False,
            'score': 0,
            'max_score': 100
        }
        
        username = claim_data.get('username')
        issue_url = claim_data.get('issue_url')
        
        # 1. Check for duplicate claims (20 points)
        is_duplicate = self.check_duplicate_claims(issue_url, username)
        results['verifications']['duplicate_check'] = {
            'passed': not is_duplicate,
            'details': 'Duplicate claim detected' if is_duplicate else 'No previous claims',
            'points': 0 if is_duplicate else 20
        }
        
        if is_duplicate:
            results['passed'] = False
            return results
        
        # 2. Verify star count (20 points)
        repo = claim_data.get('repo', 'Scottcjn/rustchain-bounties')
        has_starred, total_stars = self.verify_star_count(username, repo)
        results['verifications']['star_verification'] = {
            'passed': has_starred,
            'details': f'User has starred: {has_starred}, Total stars: {total_stars}',
            'points': 20 if has_starred else 0
        }
        
        # 3. Verify follow status (10 points)
        following_target = claim_data.get('following_target', 'Scottcjn')
        is_following = self.verify_follow_status(username, following_target)
        results['verifications']['follow_verification'] = {
            'passed': is_following,
            'details': f'Following @{following_target}: {is_following}',
            'points': 10 if is_following else 0
        }
        
        # 4. Verify wallet existence (20 points)
        miner_id = claim_data.get('miner_id')
        if miner_id:
            wallet_exists, balance = self.verify_wallet_existence(miner_id)
            results['verifications']['wallet_verification'] = {
                'passed': wallet_exists,
                'details': f'Wallet exists: {wallet_exists}, Balance: {balance} RTC',
                'points': 20 if wallet_exists else 0
            }
        
        # 5. Verify article/URL (30 points)
        article_url = claim_data.get('article_url')
        if article_url:
            if 'dev.to' in article_url:
                meets_req, word_count, title = self.verify_devto_article(username)
                results['verifications']['article_verification'] = {
                    'passed': meets_req,
                    'details': f'Title: {title}, Word count: {word_count}',
                    'points': 30 if meets_req else 0
                }
            elif 'medium.com' in article_url:
                meets_req, word_count = self.verify_medium_article(article_url)
                results['verifications']['article_verification'] = {
                    'passed': meets_req,
                    'details': f'Word count: {word_count}',
                    'points': 30 if meets_req else 0
                }
        
        # Calculate total score
        total_score = sum(v.get('points', 0) for v in results['verifications'].values())
        results['score'] = total_score
        results['passed'] = total_score >= 80  # Need 80% to pass
        
        return results


def main():
    """Test the verifier"""
    verifier = BountyVerifier()
    
    # Test with sample data
    test_claim = {
        'username': 'newffnow',
        'issue_url': 'https://github.com/Scottcjn/rustchain-bounties/issues/747',
        'repo': 'Scottcjn/rustchain-bounties',
        'following_target': 'Scottcjn',
        'miner_id': 'newffnow-github',
        'article_url': None
    }
    
    print("Running verification tests...")
    results = verifier.full_verification(test_claim)
    print(json.dumps(results, indent=2))
    
    return results


if __name__ == '__main__':
    main()
