"""
Content Filtering Service for Piso WiFi

This service manages DNS-based content filtering using dnsmasq:
- Block adult content
- Block gambling sites
- Block social media
- Custom domain blocking
"""
import subprocess
import logging
import os
from dashboard.models import DeviceConfig

logger = logging.getLogger(__name__)


class ContentFilterService:
    """Service to manage content filtering via DNS"""

    DNSMASQ_CONFIG = '/etc/dnsmasq.d/content-filter.conf'
    BLOCKED_IP = '0.0.0.0'

    # Common domains for each category
    ADULT_DOMAINS = [
        'pornhub.com', 'xvideos.com', 'xnxx.com', 'xhamster.com',
        'redtube.com', 'youporn.com', 'tube8.com', 'spankbang.com',
        'chaturbate.com', 'livejasmin.com', 'stripchat.com',
    ]

    GAMBLING_DOMAINS = [
        'bet365.com', 'betway.com', 'pokerstars.com', '888casino.com',
        'williamhill.com', 'paddypower.com', 'unibet.com', 'bwin.com',
        'betfair.com', 'draftkings.com', 'fanduel.com',
        'philweb.com', 'pagcor.ph',  # Philippine gambling sites
    ]

    SOCIAL_MEDIA_DOMAINS = [
        'facebook.com', 'fb.com', 'instagram.com', 'twitter.com',
        'x.com', 'tiktok.com', 'snapchat.com', 'pinterest.com',
        'reddit.com', 'tumblr.com', 'linkedin.com',
    ]

    def __init__(self):
        self.config = DeviceConfig.get_config()

    def update_filter(self):
        """Update content filter rules based on settings"""
        if not self.config.content_filter_enabled:
            self._clear_filter()
            return True

        try:
            blocked_domains = []

            # Add category-based blocks
            if self.config.block_adult_content:
                blocked_domains.extend(self.ADULT_DOMAINS)

            if self.config.block_gambling:
                blocked_domains.extend(self.GAMBLING_DOMAINS)

            if self.config.block_social_media:
                blocked_domains.extend(self.SOCIAL_MEDIA_DOMAINS)

            # Add custom blocked domains
            if self.config.custom_blocked_domains:
                custom = [d.strip().lower() for d in self.config.custom_blocked_domains.split('\n')
                         if d.strip() and not d.strip().startswith('#')]
                blocked_domains.extend(custom)

            # Generate dnsmasq config
            self._write_dnsmasq_config(blocked_domains)

            # Reload dnsmasq
            self._reload_dnsmasq()

            logger.info(f"Content filter updated with {len(blocked_domains)} blocked domains")
            return True
        except Exception as e:
            logger.error(f"Failed to update content filter: {e}")
            return False

    def _write_dnsmasq_config(self, blocked_domains):
        """Write blocked domains to dnsmasq config file"""
        config_lines = [
            '# Piso WiFi Content Filter',
            '# Auto-generated - do not edit manually',
            '',
        ]

        for domain in set(blocked_domains):  # Remove duplicates
            # Block the domain and all subdomains
            config_lines.append(f'address=/{domain}/{self.BLOCKED_IP}')

        config_content = '\n'.join(config_lines)

        # Write to temp file first, then move (atomic operation)
        temp_file = f'{self.DNSMASQ_CONFIG}.tmp'
        with open(temp_file, 'w') as f:
            f.write(config_content)

        # Move to final location with sudo
        subprocess.run(['sudo', 'mv', temp_file, self.DNSMASQ_CONFIG], check=True)
        subprocess.run(['sudo', 'chmod', '644', self.DNSMASQ_CONFIG], check=True)

    def _clear_filter(self):
        """Remove content filter rules"""
        try:
            if os.path.exists(self.DNSMASQ_CONFIG):
                subprocess.run(['sudo', 'rm', self.DNSMASQ_CONFIG], check=True)
                self._reload_dnsmasq()
                logger.info("Content filter cleared")
        except Exception as e:
            logger.error(f"Failed to clear content filter: {e}")

    def _reload_dnsmasq(self):
        """Reload dnsmasq to apply changes"""
        try:
            subprocess.run(['sudo', 'systemctl', 'reload', 'dnsmasq'], check=True)
            logger.info("dnsmasq reloaded")
        except Exception as e:
            logger.warning(f"Failed to reload dnsmasq: {e}")
            # Try restart as fallback
            try:
                subprocess.run(['sudo', 'systemctl', 'restart', 'dnsmasq'], check=True)
            except:
                pass

    def add_blocked_domain(self, domain: str) -> bool:
        """Add a domain to the custom block list"""
        domain = domain.lower().strip()
        if not domain:
            return False

        current = self.config.custom_blocked_domains or ''
        domains = [d.strip() for d in current.split('\n') if d.strip()]

        if domain not in domains:
            domains.append(domain)
            self.config.custom_blocked_domains = '\n'.join(domains)
            self.config.save()
            self.update_filter()

        return True

    def remove_blocked_domain(self, domain: str) -> bool:
        """Remove a domain from the custom block list"""
        domain = domain.lower().strip()
        if not domain:
            return False

        current = self.config.custom_blocked_domains or ''
        domains = [d.strip() for d in current.split('\n') if d.strip() and d.strip().lower() != domain]

        self.config.custom_blocked_domains = '\n'.join(domains)
        self.config.save()
        self.update_filter()

        return True

    def get_status(self) -> dict:
        """Get current content filter status"""
        blocked_count = 0
        if self.config.content_filter_enabled:
            if self.config.block_adult_content:
                blocked_count += len(self.ADULT_DOMAINS)
            if self.config.block_gambling:
                blocked_count += len(self.GAMBLING_DOMAINS)
            if self.config.block_social_media:
                blocked_count += len(self.SOCIAL_MEDIA_DOMAINS)
            if self.config.custom_blocked_domains:
                blocked_count += len([d for d in self.config.custom_blocked_domains.split('\n') if d.strip()])

        return {
            'enabled': self.config.content_filter_enabled,
            'adult_blocked': self.config.block_adult_content,
            'gambling_blocked': self.config.block_gambling,
            'social_media_blocked': self.config.block_social_media,
            'total_blocked_domains': blocked_count,
            'custom_domains': [d.strip() for d in (self.config.custom_blocked_domains or '').split('\n') if d.strip()]
        }


# Singleton instance
_content_filter_service = None


def get_content_filter_service() -> ContentFilterService:
    """Get the singleton content filter service instance"""
    global _content_filter_service
    if _content_filter_service is None:
        _content_filter_service = ContentFilterService()
    return _content_filter_service
