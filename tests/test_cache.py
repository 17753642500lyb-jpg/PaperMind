import sys
import os
import time
import tempfile
import shutil
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from webapp.cache import CacheManager


class TestCacheManager:
    def setup_method(self):
        self.test_dir = tempfile.mkdtemp()
        self.cache = CacheManager(cache_dir=self.test_dir, ttl=2)

    def teardown_method(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_set_and_get(self):
        self.cache.set('key1', {'data': 'value'})
        result = self.cache.get('key1')
        assert result == {'data': 'value'}

    def test_get_nonexistent(self):
        assert self.cache.get('nonexistent') is None

    def test_delete(self):
        self.cache.set('key1', 'value')
        self.cache.delete('key1')
        assert self.cache.get('key1') is None

    def test_clear(self):
        self.cache.set('key1', 'value1')
        self.cache.set('key2', 'value2')
        self.cache.clear()
        assert self.cache.get('key1') is None
        assert self.cache.get('key2') is None

    def test_ttl_expiration(self):
        self.cache.set('key1', 'value')
        assert self.cache.get('key1') == 'value'
        time.sleep(3)
        assert self.cache.get('key1') is None

    def test_file_cache_key(self):
        # Create a temp file for testing
        tmp_file = os.path.join(self.test_dir, 'test.txt')
        with open(tmp_file, 'w') as f:
            f.write('test')
        
        key1 = self.cache.get_file_cache_key(tmp_file, {'opt': 'a'})
        key2 = self.cache.get_file_cache_key(tmp_file, {'opt': 'b'})
        assert key1 != key2

    def test_same_key_same_data(self):
        key1 = self.cache._get_key({'a': 1})
        key2 = self.cache._get_key({'a': 1})
        assert key1 == key2

    def test_different_key_different_data(self):
        key1 = self.cache._get_key({'a': 1})
        key2 = self.cache._get_key({'a': 2})
        assert key1 != key2

    def test_string_key(self):
        key = self.cache._get_key('hello')
        assert isinstance(key, str)
        assert len(key) == 32  # MD5 hex digest
