"""The committed WinRT DLLs are used only while they match WineGDK's pin, patches/winegdk and native/winrt."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import winrt_cache


class WinRTCacheTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / 'patches/winegdk').mkdir(parents=True)
        (self.root / 'patches/winegdk/0001-a.patch').write_text('a\n')
        (self.root / 'native/winrt').mkdir(parents=True)
        (self.root / 'native/winrt/a.h').write_text('a\n')
        self.pin('abc')
        self.cache = self.root / 'cache'
        self.cache.mkdir()
        for name in winrt_cache.DLLS:
            (self.cache / name).write_bytes(b'MZ ' + name.encode())
        winrt_cache.write_record(self.cache, self.root)

    def pin(self, commit):
        (self.root / 'sources.lock.json').write_text(json.dumps({'WineGDK': {'commit': commit}}))

    def found(self):
        return ' '.join(winrt_cache.problems(self.cache, self.root))

    def test_a_matching_cache_passes(self):
        self.assertEqual(self.found(), '')

    def test_changed_sources_make_it_stale(self):
        (self.root / 'patches/winegdk/0002-b.patch').write_text('b\n')
        self.assertIn('patches/winegdk', self.found())
        (self.root / 'native/winrt/a.h').write_text('changed\n')
        self.assertIn('native/winrt', self.found())
        self.pin('def')
        self.assertIn('WineGDK', self.found())

    def test_another_or_missing_dll_is_refused(self):
        (self.cache / winrt_cache.DLLS[0]).write_bytes(b'MZ other')
        self.assertIn('does not match its record', self.found())
        (self.cache / winrt_cache.DLLS[0]).unlink()
        self.assertIn('missing', self.found())

    def test_the_committed_cache_matches_this_checkout(self):
        self.assertEqual(winrt_cache.problems(winrt_cache.CACHE), [])

    def test_it_holds_what_a_launch_installs(self):
        launch = (ROOT / 'scripts/launch-experiment.py').read_text()
        for name in winrt_cache.DLLS:
            self.assertIn('"' + name.removesuffix('.dll') + '"', launch)


if __name__ == '__main__':
    unittest.main()
