#!/usr/bin/env python3

"""Unit and integration tests for _scripts/discovery.py with Format 3 gzip caches."""

import gzip
import json
import os
import sys
import tempfile
import unittest

import yaml

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import discovery  # noqa: E402
import rosdistro  # noqa: E402


def _make_package_xml(name, version='1.0.0', description='Test package'):
    return (
        '<?xml version="1.0"?>\n'
        '<package format="3">\n'
        f'  <name>{name}</name>\n'
        f'  <version>{version}</version>\n'
        f'  <description>{description}</description>\n'
        '  <maintainer email="dev@example.com">Dev</maintainer>\n'
        '  <license>Apache-2.0</license>\n'
        '</package>\n'
    )


def _build_shape_a_cache(distro_name='rolling', include_rosdep_meta=True):
    """Build a Format 3 Shape A cache dict conforming to rosdistro_cache_3.schema.json."""
    boost_meta = (
        {
            'description': 'Boost C++ Libraries development files',
            'version': '1.83.0.1ubuntu2',
            'url': 'https://packages.ubuntu.com/noble/libboost-all-dev',
        }
        if include_rosdep_meta
        else {}
    )
    return {
        'type': 'cache',
        'version': 3,
        'name': distro_name,
        'generated_at': '2026-12-10T12:00:00Z',
        'distribution_type': 'ros2',
        'distribution_status': 'rolling' if distro_name == 'rolling' else 'active',
        'python_version': 3,
        'release_platforms': {
            'ubuntu': ['noble'],
            'debian': ['trixie'],
        },
        'tags': ['release'],
        'config': {
            'release_package_resources': {
                'package.xml': {'enabled': True},
                'README.md': {'enabled': True, 'max_lines': 100},
                'CHANGELOG.rst': {'enabled': True, 'max_lines': 100},
            },
            'source_package_resources': {
                'package.xml': {'enabled': True},
                'README.md': {'enabled': True, 'max_lines': 100},
                'CHANGELOG.rst': {'enabled': True, 'max_lines': 100},
                'launch_files': {'enabled': True},
                'launch_summaries': {'enabled': True},
                'msg_files': {'enabled': True},
                'msg_definitions': {'enabled': True},
                'srv_files': {'enabled': True},
                'srv_definitions': {'enabled': True},
                'action_files': {'enabled': True},
                'action_definitions': {'enabled': True},
                'plugin_definitions': {'enabled': True},
            },
            'source_repo_metadata': {
                'stars': {'enabled': True},
                'description': {'enabled': True},
                'tags': {'enabled': True},
                'last_commit_time': {'enabled': True},
                'contributing': {'enabled': True, 'max_lines': 100},
                'readme': {'enabled': True, 'max_lines': 100},
            },
            'fallback_src_to_doc': True,
            'min_update_delta': 3600,
            'failure_retry_delta': None,
            'limit': None,
            'rosdep': {
                'enabled': True,
                'sources': ['rosdep/base.yaml'],
                'platforms': 'all',
            },
        },
        'repositories': {
            'navigation2': {
                'distribution': {
                    'doc': {
                        'type': 'git',
                        'url': 'https://github.com/ros-navigation/navigation2.git',
                        'version': 'main',
                    },
                    'release': {
                        'type': 'git',
                        'url': 'https://github.com/ros2-gbp/navigation2-release.git',
                        'version': '1.3.4-1',
                        'tags': {'release': 'release/rolling/{package}/{version}'},
                        'packages': ['nav2_bringup', 'nav2_fallback'],
                    },
                    'source': {
                        'type': 'git',
                        'url': 'https://github.com/ros-navigation/navigation2.git',
                        'version': 'main',
                    },
                    'status': 'maintained',
                    'status_description': None,
                    'status_per_package': {},
                },
                'metadata': {
                    'ref': 'a1b2c3d4e5f60123456789abcdef0123456789ab',
                    'last_update_time': '2026-12-10T11:00:00Z',
                    'stars': 2800,
                    'description': 'ROS 2 Navigation Framework and System',
                    'tags': ['navigation', 'ros2', 'robotics'],
                    'last_commit_time': '2026-12-08T18:30:00Z',
                    'readme': '# Nav2\nNavigation stack',
                    'readme_filename': 'README.md',
                    'contributing': 'Contributing Guide\n==================\nSend PRs.',
                    'contributing_filename': 'CONTRIBUTING.rst',
                    'truncation': {
                        'readme': {'kept_lines': 100, 'total_lines': 210},
                        'contributing': {'kept_lines': 100, 'total_lines': 140},
                    },
                },
                'packages': {
                    'nav2_bringup': {
                        'release': {
                            'version': '1.3.4-1',
                            'package.xml': _make_package_xml('nav2_bringup', '1.3.4'),
                            'README.md': '# nav2_bringup release',
                            'CHANGELOG.rst': 'Release changelog',
                            'truncation': {
                                'CHANGELOG.rst': {'kept_lines': 100, 'total_lines': 450},
                            },
                        },
                        'source': {
                            'package_path': 'nav2_bringup',
                            'package.xml': _make_package_xml('nav2_bringup', '1.3.5'),
                            'README.md': '# nav2_bringup source',
                            'CHANGELOG.rst': 'Source changelog',
                            'launch_files': ['launch/tb3_simulation_launch.py'],
                            'launch_summaries': {
                                'launch/tb3_simulation_launch.py': {
                                    'format': 'python',
                                    'description': 'Launch TurtleBot3 sim',
                                    'args': [
                                        {
                                            'name': 'use_sim_time',
                                            'default': 'True',
                                            'description': 'Use simulation clock',
                                            'choices': None,
                                        }
                                    ],
                                    'nodes': [
                                        {
                                            'package': 'nav2_bringup',
                                            'executable': 'nav2_node',
                                            'plugin': None,
                                            'name': 'nav2',
                                        }
                                    ],
                                    'includes': ['launch/bringup_launch.py'],
                                }
                            },
                            'msg_files': ['msg/Goal.msg'],
                            'msg_definitions': {'msg/Goal.msg': 'float64 x\nfloat64 y'},
                            'srv_files': ['srv/Plan.srv'],
                            'srv_definitions': {'srv/Plan.srv': '---\nbool ok'},
                            'action_files': ['action/Navigate.action'],
                            'action_definitions': {
                                'action/Navigate.action': 'float64 x\n---\nbool ok\n---\nfloat32 pct'
                            },
                            'plugin_definitions': {
                                'plugins.xml': '<?xml version="1.0"?><library path="nav2"/>'
                            },
                            'truncation': {
                                'CHANGELOG.rst': {'kept_lines': 100, 'total_lines': 452},
                            },
                        },
                    },
                    'nav2_fallback': {
                        'release': {
                            'version': '1.3.4-1',
                            'package.xml': _make_package_xml('nav2_fallback', '1.3.4'),
                            'README.md': '# Release fallback README',
                            'CHANGELOG.rst': 'Release fallback changelog',
                            'truncation': {
                                'README.md': {'kept_lines': 100, 'total_lines': 180},
                                'CHANGELOG.rst': {'kept_lines': 100, 'total_lines': 320},
                            },
                        },
                        'source': {
                            'package_path': 'nav2_fallback',
                            'package.xml': _make_package_xml('nav2_fallback', '1.3.5'),
                            'README.md': None,
                            'CHANGELOG.rst': None,
                            'launch_files': [],
                            'launch_summaries': {},
                            'msg_files': [],
                            'msg_definitions': {},
                            'srv_files': [],
                            'srv_definitions': {},
                            'action_files': [],
                            'action_definitions': {},
                            'plugin_definitions': {},
                        },
                    },
                },
            },
            'rst_root_repo': {
                'distribution': {
                    'source': {
                        'type': 'git',
                        'url': 'https://github.com/example/rst_root_repo.git',
                        'version': 'rolling',
                    },
                    'status': 'developed',
                },
                'metadata': {
                    'ref': '1111222233334444555566667777888899990000',
                    'last_update_time': '2026-12-10T10:00:00Z',
                    'stars': 42,
                    'description': 'Single root package with plain RST README',
                    'tags': ['rst'],
                    'last_commit_time': '2026-12-07T09:15:00Z',
                    # Deliberately no `.. `, `` `_ ``, or `::\n` so heuristic alone would miss RST.
                    'readme': 'RST Root Repo\n=============\n\nSimple heading only.',
                    'readme_filename': 'README.rst',
                    'truncation': {
                        'readme': {'kept_lines': 100, 'total_lines': 160},
                    },
                },
                'packages': {
                    'rst_root_pkg': {
                        'source': {
                            'package_path': '',
                            'package.xml': _make_package_xml('rst_root_pkg', '0.2.0'),
                            'launch_files': [],
                            'launch_summaries': {},
                            'msg_files': [],
                            'msg_definitions': {},
                            'srv_files': [],
                            'srv_definitions': {},
                            'action_files': [],
                            'action_definitions': {},
                            'plugin_definitions': {},
                        },
                    },
                },
            },
            'third_party_vendor': {
                'distribution': {
                    'release': {
                        'type': 'git',
                        'url': 'https://github.com/ros2-gbp/third_party_vendor-release.git',
                        'version': '2.4.0-1',
                        'tags': {'release': 'release/rolling/{package}/{version}'},
                    },
                    'source': {
                        'type': 'git',
                        'url': 'https://github.com/upstream/third_party_vendor.git',
                        'version': 'main',
                    },
                    'status': 'maintained',
                },
                'metadata': {
                    'ref': 'deadbeefdeadbeefdeadbeefdeadbeefdeadbeef',
                    'last_update_time': '2026-12-10T08:00:00Z',
                    'stars': 512,
                    'description': 'Upstream C++ library without source package.xml',
                    'tags': ['cpp', 'vendor'],
                    'last_commit_time': '2026-12-01T12:00:00Z',
                    'readme': '# Third Party Vendor',
                    'readme_filename': 'README.md',
                },
                'packages': {
                    'third_party_vendor': {
                        'release': {
                            'version': '2.4.0-1',
                            'package.xml': _make_package_xml('third_party_vendor', ':{version}'),
                            'README.md': '# Bloom Release README',
                        },
                    },
                },
            },
            'release_only_repo': {
                'distribution': {
                    'release': {
                        'type': 'git',
                        'url': 'https://github.com/ros2-gbp/release_only_repo-release.git',
                        'version': '3.1.2-1',
                        'tags': {'release': 'release/rolling/{package}/{version}'},
                    },
                    'status': 'maintained',
                },
                'packages': {
                    'release_only_repo': {
                        'release': {
                            'version': '3.1.2-1',
                            'package.xml': _make_package_xml('release_only_repo', ':{version}'),
                            'CHANGELOG.rst': '3.1.2 release notes',
                        },
                    },
                },
            },
            'failed_crawl_repo': {
                'distribution': {
                    'release': {
                        'type': 'git',
                        'url': 'https://github.com/ros2-gbp/failed_crawl_repo-release.git',
                        'version': '0.9.1-1',
                        'tags': {'release': 'release/rolling/{package}/{version}'},
                        'packages': ['failed_crawl_repo', 'failed_crawl_broken_pkg'],
                    },
                    'source': {
                        'type': 'git',
                        'url': 'https://github.com/example/deleted-repo.git',
                        'version': 'main',
                    },
                    'status': 'unmaintained',
                },
                'packages': {
                    'failed_crawl_repo': {
                        'release': {
                            'version': '0.9.1-1',
                            'package.xml': _make_package_xml('failed_crawl_repo', '0.9.1'),
                        },
                    },
                },
                'source_failure': {
                    'url': 'https://github.com/example/deleted-repo.git',
                    'version': 'main',
                    'failed_at': '2026-12-10T11:30:00Z',
                    'permanent': True,
                    'error': 'HTTP 404 Not Found',
                },
                'release_failures': {
                    'failed_crawl_broken_pkg': {
                        'url': 'https://github.com/ros2-gbp/failed_crawl_repo-release.git',
                        'version': '0.9.1-1',
                        'tag': 'release/rolling/failed_crawl_broken_pkg/0.9.1-1',
                        'failed_at': '2026-12-10T11:35:00Z',
                        'permanent': False,
                        'error': 'Release tag missing on remote',
                    },
                },
            },
            'doc_fallback_repo': {
                'distribution': {
                    'doc': {
                        'type': 'git',
                        'url': 'https://github.com/example/doc_fallback_repo.git',
                        'version': None,
                    },
                    'status': 'maintained',
                },
                'metadata': {
                    'ref': 'feedface00001111222233334444555566667777',
                    'last_update_time': '2026-12-10T09:00:00Z',
                    'last_commit_time': '2026-12-05T00:00:00Z',
                },
                'packages': {
                    'doc_pkg': {
                        'source': {
                            'package_path': '',
                            'package.xml': _make_package_xml('doc_pkg', '0.1.0'),
                        },
                    },
                },
            },
            'split_release_repo': {
                'distribution': {
                    'release': {
                        'type': 'git',
                        'url': 'https://github.com/ros2-gbp/split_release_repo-release.git',
                        'version': '1.2.0-1',
                        'tags': {'release': 'release/rolling/{package}/{version}'},
                        'packages': ['moved_pkg'],
                    },
                    'status': 'maintained',
                },
                'packages': {
                    'moved_pkg': {
                        'release': {
                            'version': '1.2.0-1',
                            'package.xml': _make_package_xml('moved_pkg', '1.2.0'),
                            'CHANGELOG.rst': '1.2.0 changelog from release repo',
                        },
                    },
                },
            },
            'split_source_repo': {
                'distribution': {
                    'source': {
                        'type': 'git',
                        'url': 'https://github.com/example/split_source_repo.git',
                        'version': 'main',
                    },
                    'status': 'developed',
                },
                'metadata': {
                    'ref': '0123456789abcdef0123456789abcdef01234567',
                    'last_update_time': '2026-12-10T09:30:00Z',
                },
                'packages': {
                    'moved_pkg': {
                        'source': {
                            'package_path': 'moved_pkg',
                            'package.xml': _make_package_xml('moved_pkg', '1.3.0'),
                            'README.md': '# Moved pkg source README',
                        },
                    },
                },
            },
        },
        'rosdep_resources': {
            'last_update_time': '2026-12-10T12:00:00Z',
            'sources': [
                'https://raw.githubusercontent.com/ros/rosdistro/master/rosdep/base.yaml'
            ],
            'provider_state': {},
            'keys': {
                'boost': {
                    'raw': {'ubuntu': ['libboost-all-dev']},
                    'resolved': {
                        'ubuntu': {
                            '*': {
                                'apt': {
                                    'packages': {
                                        'libboost-all-dev': boost_meta,
                                    }
                                }
                            }
                        }
                    },
                },
            },
        },
    }


def _build_legacy_format2_cache(distro_name='foxy'):
    return {
        'type': 'cache',
        'version': 2,
        'name': distro_name,
        'distribution_file': {
            'type': 'distribution',
            'version': 2,
            'release_platforms': {'ubuntu': ['focal']},
            'repositories': {
                'legacy_repo': {
                    'release': {
                        'url': 'https://github.com/ros2-gbp/legacy_repo-release.git',
                        'version': '1.0.0-1',
                        'tags': {'release': 'release/foxy/{package}/{version}'},
                    },
                    'status': 'end-of-life',
                },
            },
        },
        'release_package_xmls': {
            'legacy_repo': _make_package_xml('legacy_repo', ':{version}'),
        },
        'source_repo_package_xmls': {},
    }


class TestDiscoveryFormat3Gzip(unittest.TestCase):
    def test_get_truncation_reads_shape_a_key_only(self):
        self.assertEqual(
            discovery._get_truncation(
                {'truncation': {'README.md': {'kept_lines': 100, 'total_lines': 250}}},
                'README.md',
            ),
            {'kept_lines': 100, 'total_lines': 250},
        )
        self.assertIsNone(
            discovery._get_truncation(
                {'_truncation': {'CHANGELOG.rst': {'kept_lines': 50, 'total_lines': 120}}},
                'CHANGELOG.rst',
            )
        )
        self.assertIsNone(discovery._get_truncation({'truncation': {}}, 'README.md'))

    def test_doc_filename_uses_explicit_metadata_or_default(self):
        from rosdistro.source_repository_cache import SourceRepositoryCache

        # Explicit readme_filename from Format 3 metadata is preserved verbatim
        explicit_cache = SourceRepositoryCache({
            '_ref': 'abc',
            '_readme': 'Title\n=====\nNo directives.',
            '_readme_filename': 'README.rst',
        })
        content, filename, trunc = discovery._extract_doc_from_repo_metadata(
            explicit_cache, 'readme', discovery.README_CANDIDATES[0]
        )
        self.assertEqual(content, 'Title\n=====\nNo directives.')
        self.assertEqual(filename, 'README.rst')
        self.assertIsNone(trunc)

        # Without explicit readme_filename, defaults cleanly to README.md without heuristics
        default_cache = SourceRepositoryCache({
            '_ref': 'abc',
            '_readme': '.. note::\n   RST directive without filename metadata.',
        })
        _, filename, _ = discovery._extract_doc_from_repo_metadata(
            default_cache, 'readme', discovery.README_CANDIDATES[0]
        )
        self.assertEqual(filename, 'README.md')

    def test_schema_validation_if_jsonschema_installed(self):
        schema_path = os.path.join(
            os.path.dirname(rosdistro.__file__), 'rosdistro_cache_3.schema.json'
        )
        self.assertTrue(os.path.isfile(schema_path))
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema = json.load(f)
        self.assertIn('repositories', schema.get('required', []))
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            return
        Draft202012Validator(schema).validate(_build_shape_a_cache('rolling'))

    def test_discover_repos_reads_format3_gzip_and_legacy_format2_fallback(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            rolling_cache = _build_shape_a_cache('rolling', include_rosdep_meta=False)
            jazzy_cache = _build_shape_a_cache('jazzy', include_rosdep_meta=True)
            foxy_cache = _build_legacy_format2_cache('foxy')

            rolling_gz = os.path.join(tmpdir, 'rolling-extended-cache.json.gz')
            with gzip.open(rolling_gz, 'wb') as f:
                f.write(
                    json.dumps(rolling_cache, separators=(',', ':'), sort_keys=True).encode('utf-8')
                )

            jazzy_gz = os.path.join(tmpdir, 'jazzy-extended-cache.json.gz')
            with gzip.open(jazzy_gz, 'wb') as f:
                f.write(
                    json.dumps(jazzy_cache, separators=(',', ':'), sort_keys=True).encode('utf-8')
                )

            foxy_yaml_gz = os.path.join(tmpdir, 'foxy-cache.yaml.gz')
            with gzip.open(foxy_yaml_gz, 'wb') as f:
                f.write(yaml.safe_dump(foxy_cache).encode('utf-8'))

            index_path = os.path.join(tmpdir, 'index-v4.yaml')
            index_data = {
                'type': 'index',
                'version': 4,
                'distributions': {
                    'rolling': {
                        'distribution': ['rolling/distribution.yaml'],
                        'distribution_cache': 'rolling-cache.yaml.gz',
                        'extended_distribution_cache': 'rolling-extended-cache.json.gz',
                        'distribution_type': 'ros2',
                        'distribution_status': 'rolling',
                        'python_version': 3,
                    },
                    'jazzy': {
                        'distribution': ['jazzy/distribution.yaml'],
                        # Omit extended_distribution_cache to verify index derives .json.gz.
                        'distribution_cache': 'jazzy-cache.yaml.gz',
                        'distribution_type': 'ros2',
                        'distribution_status': 'active',
                        'python_version': 3,
                    },
                    'foxy': {
                        'distribution': ['foxy/distribution.yaml'],
                        'distribution_cache': 'foxy-cache.yaml.gz',
                        'distribution_type': 'ros2',
                        'distribution_status': 'end-of-life',
                        'python_version': 3,
                    },
                },
            }
            with open(index_path, 'w', encoding='utf-8') as f:
                yaml.safe_dump(index_data, f)

            out_discovery = os.path.join(tmpdir, 'discovery.json')
            out_errors = os.path.join(tmpdir, 'discovery_errors.json')
            out_rosdeps = os.path.join(tmpdir, 'rosdeps.json')

            config = {
                'distros': ['jazzy', 'rolling'],
                'old_distros': ['foxy'],
            }
            repos, errors = discovery.discover_repos(
                config,
                out_discovery,
                out_errors,
                index_url=index_path,
                rosdeps_path=out_rosdeps,
            )

            with open(out_discovery, 'r', encoding='utf-8') as f:
                loaded_repos = json.load(f)
            with open(out_errors, 'r', encoding='utf-8') as f:
                loaded_errors = json.load(f)
            with open(out_rosdeps, 'r', encoding='utf-8') as f:
                loaded_rosdeps = json.load(f)

            self.assertEqual(repos, loaded_repos)
            self.assertEqual(errors, loaded_errors)

            rolling_by_name = {r['name']: r for r in loaded_repos['rolling']}

            # 1. Multi-package repo with full metadata, assets, explicit doc filenames, truncation
            nav2 = rolling_by_name['navigation2']
            self.assertEqual(nav2['stars'], 2800)
            self.assertEqual(nav2['description'], 'ROS 2 Navigation Framework and System')
            self.assertEqual(nav2['tags'], ['navigation', 'ros2', 'robotics'])
            self.assertEqual(nav2['last_commit_time'], '2026-12-08')
            self.assertEqual(nav2['readme_filename'], 'README.md')
            self.assertEqual(nav2['readme_truncation'], {'kept_lines': 100, 'total_lines': 210})
            self.assertEqual(nav2['contributing_filename'], 'CONTRIBUTING.rst')
            self.assertEqual(
                nav2['contributing_truncation'], {'kept_lines': 100, 'total_lines': 140}
            )
            self.assertTrue(nav2['release'])

            bringup = nav2['packages']['nav2_bringup']
            self.assertEqual(bringup['package_path'], 'nav2_bringup')
            self.assertEqual(bringup['readme'], '# nav2_bringup source')
            self.assertEqual(bringup['changelog'], 'Source changelog')
            self.assertEqual(
                bringup['changelog_truncation'], {'kept_lines': 100, 'total_lines': 452}
            )
            self.assertEqual(bringup['launch_files'], ['launch/tb3_simulation_launch.py'])
            self.assertIn('launch/tb3_simulation_launch.py', bringup['launch_summaries'])
            self.assertEqual(bringup['msg_definitions'], {'msg/Goal.msg': 'float64 x\nfloat64 y'})
            self.assertEqual(bringup['srv_definitions'], {'srv/Plan.srv': '---\nbool ok'})
            self.assertIn('action/Navigate.action', bringup['action_definitions'])
            self.assertIn('plugins.xml', bringup['plugin_definitions'])

            # Source package missing docs falls back to release docs + release truncation
            fallback = nav2['packages']['nav2_fallback']
            self.assertEqual(fallback['readme'], '# Release fallback README')
            self.assertEqual(
                fallback['readme_truncation'], {'kept_lines': 100, 'total_lines': 180}
            )
            self.assertEqual(fallback['changelog'], 'Release fallback changelog')
            self.assertEqual(
                fallback['changelog_truncation'], {'kept_lines': 100, 'total_lines': 320}
            )

            # 2. Single-package root repo with explicit README.rst filename & truncation
            rst_repo = rolling_by_name['rst_root_repo']
            self.assertEqual(rst_repo['readme_filename'], 'README.rst')
            self.assertEqual(rst_repo['readme_truncation'], {'kept_lines': 100, 'total_lines': 160})
            rst_pkg = rst_repo['packages']['rst_root_pkg']
            self.assertEqual(rst_pkg['readme'], rst_repo['readme'])
            self.assertEqual(rst_pkg['readme_filename'], 'README.rst')
            self.assertEqual(rst_pkg['readme_truncation'], {'kept_lines': 100, 'total_lines': 160})

            # 3. Third-party upstream repo: 0 source pkgs, metadata preserved + release pkg extracted
            vendor = rolling_by_name['third_party_vendor']
            self.assertEqual(vendor['stars'], 512)
            self.assertEqual(
                vendor['description'], 'Upstream C++ library without source package.xml'
            )
            self.assertEqual(vendor['tags'], ['cpp', 'vendor'])
            self.assertEqual(vendor['last_commit_time'], '2026-12-01')
            self.assertEqual(vendor['readme'], '# Third Party Vendor')
            self.assertEqual(vendor['readme_filename'], 'README.md')
            vendor_pkg = vendor['packages']['third_party_vendor']
            self.assertIn('<version>2.4.0</version>', vendor_pkg['package.xml'])
            self.assertEqual(vendor_pkg['readme'], '# Bloom Release README')

            # 4. Release-only repo: no metadata, no source_failure, release manifest populated
            rel_only = rolling_by_name['release_only_repo']
            self.assertEqual(rel_only['version'], 'release/rolling/release_only_repo/3.1.2-1')
            self.assertIn('<version>3.1.2</version>', rel_only['manifest'])
            self.assertIn('release_only_repo', rel_only['packages'])
            self.assertNotIn('release_only_repo', loaded_errors)

            # 5. Failed source crawl & release package failure surfaced under owning repo
            failed_repo = rolling_by_name['failed_crawl_repo']
            self.assertIn('failed_crawl_repo', failed_repo['packages'])
            self.assertIn('failed_crawl_repo', loaded_errors)
            rolling_fail_msgs = [
                e['msg']
                for e in loaded_errors['failed_crawl_repo']
                if e['repo_id'] == 'rolling/failed_crawl_repo'
            ]
            self.assertEqual(len(rolling_fail_msgs), 2)
            source_fail_msg = next(m for m in rolling_fail_msgs if 'Source repository crawl' in m)
            self.assertIn('permanent failure', source_fail_msg)
            self.assertIn('HTTP 404 Not Found', source_fail_msg)
            self.assertIn('url=https://github.com/example/deleted-repo.git', source_fail_msg)
            self.assertIn('version=main', source_fail_msg)
            self.assertIn('failed_at=2026-12-10T11:30:00Z', source_fail_msg)

            release_fail_msg = next(
                m for m in rolling_fail_msgs if 'Release package "failed_crawl_broken_pkg"' in m
            )
            self.assertIn('transient failure', release_fail_msg)
            self.assertIn('Release tag missing on remote', release_fail_msg)
            self.assertIn(
                'url=https://github.com/ros2-gbp/failed_crawl_repo-release.git',
                release_fail_msg,
            )
            self.assertIn('version=0.9.1-1', release_fail_msg)
            self.assertIn(
                'tag=release/rolling/failed_crawl_broken_pkg/0.9.1-1',
                release_fail_msg,
            )
            self.assertIn('failed_at=2026-12-10T11:35:00Z', release_fail_msg)
            self.assertNotIn('failed_crawl_broken_pkg', loaded_errors)

            # 6. Doc-fallback repo with None version resolves to metadata.ref
            doc_repo = rolling_by_name['doc_fallback_repo']
            self.assertEqual(doc_repo['uri'], 'https://github.com/example/doc_fallback_repo.git')
            self.assertEqual(doc_repo['version'], 'feedface00001111222233334444555566667777')
            self.assertIn('doc_pkg', doc_repo['packages'])

            # 6b. Moved/split package across release repo and source repo
            split_src = rolling_by_name['split_source_repo']
            self.assertIn('moved_pkg', split_src['packages'])
            self.assertEqual(split_src['packages']['moved_pkg']['readme'], '# Moved pkg source README')
            self.assertEqual(
                split_src['packages']['moved_pkg']['changelog'],
                '1.2.0 changelog from release repo',
            )
            split_rel = rolling_by_name['split_release_repo']
            self.assertIn('moved_pkg', split_rel['packages'])

            # 7. Jazzy derived -extended-cache.json.gz and populated rosdep fallback metadata
            jazzy_by_name = {r['name']: r for r in loaded_repos['jazzy']}
            self.assertIn('navigation2', jazzy_by_name)
            self.assertIn('boost', loaded_rosdeps)
            self.assertEqual(
                loaded_rosdeps['boost']['description'],
                'Boost C++ Libraries development files',
            )
            boost_resolved_pkg = loaded_rosdeps['boost']['resolved']['ubuntu']['*']['apt'][
                'packages'
            ]['libboost-all-dev']
            self.assertEqual(boost_resolved_pkg['version'], '1.83.0.1ubuntu2')

            # 8. Legacy Format 2 foxy-cache.yaml.gz fallback works seamlessly alongside Format 3
            foxy_by_name = {r['name']: r for r in loaded_repos['foxy']}
            self.assertIn('legacy_repo', foxy_by_name)
            self.assertIn('<version>1.0.0</version>', foxy_by_name['legacy_repo']['manifest'])
            self.assertIn('legacy_repo', foxy_by_name['legacy_repo']['packages'])


if __name__ == '__main__':
    unittest.main()
