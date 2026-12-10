#!/usr/bin/env python3

"""Prepare JSON files with discovered repos, errors, and rosdeps from rosdistro caches."""

import argparse
from collections import defaultdict
import copy
import json
import os
import sys

from rosdistro import (
    get_extended_cached_distribution,
    get_index_url,
)
from rosdistro.distribution_cache_generator import generate_distribution_caches
import yaml

DISCOVERY_RESULTS = '_artifacts/discovery.json'
DISCOVERY_ERRORS = '_artifacts/discovery_errors.json'
ROSDEP_RESULTS = '_artifacts/rosdeps.json'
DEFAULT_CONFIG = ['_config.yml', 'index.yml']

README_CANDIDATES = ('README.md', 'README.rst', 'README.txt', 'README')
CHANGELOG_CANDIDATES = ('CHANGELOG.rst', 'CHANGELOG.md', 'CHANGELOG.txt', 'CHANGELOG')
CONTRIBUTING_CANDIDATES = (
    'CONTRIBUTING.md',
    'CONTRIBUTING.rst',
    'CONTRIBUTING.txt',
    'CONTRIBUTING',
)


class IndexException(Exception):
    def __init__(self, msg, repo_id='UNKNOWN'):
        super().__init__(msg)
        self.msg = msg
        self.repo_id = repo_id
        print(f'ERROR ({self.repo_id}): {self.msg}')

    def to_dict(self):
        return {'msg': self.msg, 'repo_id': self.repo_id}


def _resolve_version(version, repo_cache=None):
    if version is not None and str(version) not in ('HEAD', 'REMOTE_HEAD'):
        return str(version)
    if repo_cache is not None and repo_cache.ref():
        return str(repo_cache.ref())
    return 'HEAD'


def _format_commit_date(raw_date):
    if not raw_date:
        return None
    date_str = str(raw_date).strip()
    if len(date_str) >= 10:
        return date_str[:10]
    return date_str


def _get_release_repo_version(release_repo, repo_cache=None):
    if (
        release_repo.version is not None
        and 'release' in release_repo.tags
        and release_repo.package_names
    ):
        return release_repo.get_release_tag(release_repo.package_names[0])
    return _resolve_version(release_repo.version, repo_cache=repo_cache)


def _get_cached_release_manifest(dist, release_repo):
    release_version = (
        str(release_repo.version).split('-')[0]
        if release_repo.version is not None
        else '0.0.0'
    )
    for pkg_name in release_repo.package_names:
        manifest_xml = dist.get_release_package_xml(pkg_name)
        if manifest_xml is not None:
            return manifest_xml.replace(':{version}', release_version)
    return None


def _is_valid_doc(content):
    return isinstance(content, str) and bool(content) and content != 'Missing'


def _looks_like_rst(content):
    if not isinstance(content, str):
        return False
    return (
        content.startswith('.. ')
        or '\n.. ' in content
        or '`_' in content
        or '::\n' in content
    )


def _normalize_truncation(entry):
    if not isinstance(entry, dict) or 'kept_lines' not in entry or 'total_lines' not in entry:
        return None
    return {
        'kept_lines': int(entry['kept_lines']),
        'total_lines': int(entry['total_lines']),
    }


def _get_truncation(mapping, key):
    if not isinstance(mapping, dict) or not key:
        return None
    trunc_map = mapping.get('truncation')
    if not isinstance(trunc_map, dict):
        return None
    return _normalize_truncation(trunc_map.get(str(key)))


def _get_repo_doc_filename(repo_cache, meta_key):
    accessor = getattr(repo_cache, f'{meta_key}_filename', None)
    if callable(accessor):
        filename = accessor()
        if isinstance(filename, str) and filename.strip():
            return filename.strip()
    filename = repo_cache.get_metadata(f'{meta_key}_filename')
    if isinstance(filename, str) and filename.strip():
        return filename.strip()
    return None


def _extract_doc_from_mapping(mapping, candidates, fallback_key=None, truncation_getter=None):
    if not isinstance(mapping, dict):
        return None, None, None

    def _lookup_truncation(key):
        if callable(truncation_getter):
            trunc = _normalize_truncation(truncation_getter(key))
            if trunc is not None:
                return trunc
        return _get_truncation(mapping, key)

    for filename in candidates:
        content = mapping.get(filename)
        if _is_valid_doc(content):
            return content, filename, _lookup_truncation(filename)
    if fallback_key:
        val = mapping.get(fallback_key)
        trunc = _lookup_truncation(fallback_key)
        explicit_filename = mapping.get(f'{fallback_key}_filename')
        if isinstance(explicit_filename, str):
            explicit_filename = explicit_filename.strip() or None
        else:
            explicit_filename = None
        if isinstance(val, dict):
            content = val.get('content')
            filename = val.get('filename') or explicit_filename or candidates[0]
            if _is_valid_doc(content):
                return content, filename, trunc
        elif _is_valid_doc(val):
            filename = explicit_filename
            if not filename:
                filename = candidates[1] if len(candidates) > 1 and _looks_like_rst(val) else candidates[0]
            return val, filename, trunc
    return None, None, None


def _extract_doc_from_repo_metadata(repo_cache, meta_key, candidates, root_pkg_data=None):
    if repo_cache is None:
        return None, None, None
    get_meta_trunc = getattr(repo_cache, 'get_metadata_truncation', None)
    val = repo_cache.get_metadata(meta_key)
    explicit_filename = _get_repo_doc_filename(repo_cache, meta_key)
    if isinstance(val, dict):
        content = val.get('content')
        filename = val.get('filename') or explicit_filename or candidates[0]
        if _is_valid_doc(content):
            trunc = _normalize_truncation(get_meta_trunc(meta_key)) if callable(get_meta_trunc) else None
            return content, filename, trunc
    elif _is_valid_doc(val):
        filename = explicit_filename
        if not filename:
            if meta_key == 'readme' and isinstance(root_pkg_data, dict):
                if _is_valid_doc(root_pkg_data.get('README.md')):
                    filename = candidates[0]
                elif 'README.md' in root_pkg_data or _looks_like_rst(val):
                    filename = candidates[1] if len(candidates) > 1 else candidates[0]
                else:
                    filename = candidates[0]
            elif _looks_like_rst(val):
                filename = candidates[1] if len(candidates) > 1 else candidates[0]
            else:
                filename = candidates[0]
        trunc = _normalize_truncation(get_meta_trunc(meta_key)) if callable(get_meta_trunc) else None
        return val, filename, trunc
    for filename in candidates:
        content = repo_cache.get_metadata(filename)
        if _is_valid_doc(content):
            trunc = _normalize_truncation(get_meta_trunc(filename)) if callable(get_meta_trunc) else None
            return content, filename, trunc
    return None, None, None


def _get_dict_field(pkg_data, rel_res, key):
    val = pkg_data.get(key)
    if isinstance(val, dict):
        return val
    rel_val = rel_res.get(key)
    if isinstance(rel_val, dict):
        return rel_val
    return {}


def _extract_package_entry(
    pkg_name,
    pkg_data,
    rel_res=None,
    release_version=None,
    repo_cache=None,
    dist=None,
):
    rel_res = rel_res if isinstance(rel_res, dict) else {}
    pkg_data = pkg_data if isinstance(pkg_data, dict) else {}

    package_xml = pkg_data.get('package.xml') or rel_res.get('package.xml')
    if not package_xml:
        return None
    if release_version and ':{version}' in package_xml:
        package_xml = package_xml.replace(':{version}', release_version)

    package_path = pkg_data.get('package_path', '')
    if package_path is None:
        package_path = ''

    get_res_trunc = getattr(repo_cache, 'get_resource_truncation', None) if repo_cache is not None else None
    source_trunc_getter = (
        (lambda key: get_res_trunc(pkg_name, key)) if callable(get_res_trunc) else None
    )
    get_rel_res = getattr(dist, 'get_release_resource', None) if dist is not None else None
    release_trunc_getter = (
        (lambda key: get_rel_res(pkg_name, key, include_truncation=True)[1])
        if callable(get_rel_res)
        else None
    )

    readme, readme_filename, readme_truncation = _extract_doc_from_mapping(
        pkg_data,
        README_CANDIDATES,
        fallback_key='readme',
        truncation_getter=source_trunc_getter,
    )
    if readme is None:
        readme, readme_filename, readme_truncation = _extract_doc_from_mapping(
            rel_res,
            README_CANDIDATES,
            fallback_key='readme',
            truncation_getter=release_trunc_getter,
        )

    changelog, changelog_filename, changelog_truncation = _extract_doc_from_mapping(
        pkg_data,
        CHANGELOG_CANDIDATES,
        fallback_key='changelog',
        truncation_getter=source_trunc_getter,
    )
    if changelog is None:
        changelog, changelog_filename, changelog_truncation = _extract_doc_from_mapping(
            rel_res,
            CHANGELOG_CANDIDATES,
            fallback_key='changelog',
            truncation_getter=release_trunc_getter,
        )

    launch_files = pkg_data.get('launch_files')
    if launch_files is None:
        launch_files = rel_res.get('launch_files') or []

    msg_files = pkg_data.get('msg_files')
    if msg_files is None:
        msg_files = rel_res.get('msg_files') or []

    srv_files = pkg_data.get('srv_files')
    if srv_files is None:
        srv_files = rel_res.get('srv_files') or []

    action_files = pkg_data.get('action_files')
    if action_files is None:
        action_files = rel_res.get('action_files') or []

    extra_readmes = pkg_data.get('readmes') or rel_res.get('readmes')

    entry = {
        'name': pkg_name,
        'package_path': package_path,
        'package.xml': package_xml,
        'readme': readme,
        'readme_filename': readme_filename,
        'readme_truncation': readme_truncation,
        'changelog': changelog,
        'changelog_filename': changelog_filename,
        'changelog_truncation': changelog_truncation,
        'launch_files': launch_files,
        'msg_files': msg_files,
        'srv_files': srv_files,
        'action_files': action_files,
        'msg_definitions': _get_dict_field(pkg_data, rel_res, 'msg_definitions'),
        'srv_definitions': _get_dict_field(pkg_data, rel_res, 'srv_definitions'),
        'action_definitions': _get_dict_field(pkg_data, rel_res, 'action_definitions'),
        'plugin_definitions': _get_dict_field(pkg_data, rel_res, 'plugin_definitions'),
        'launch_summaries': _get_dict_field(pkg_data, rel_res, 'launch_summaries'),
    }
    if extra_readmes:
        entry['readmes'] = extra_readmes
    return entry


def _extract_repo_packages_and_docs(cache, dist, repo_name, repo):
    repo_cache = cache.source_repo_resources.get(repo_name)
    if repo_cache is None:
        repo_cache = dist.get_source_repo_resources(repo_name)
    release_repo = repo.release_repository
    release_version = (
        str(release_repo.version).split('-')[0]
        if release_repo is not None and release_repo.version is not None
        else '0.0.0'
    )

    packages = {}
    root_pkg_data = None
    root_pkg_name = None

    if repo_cache is not None:
        for pkg_name in sorted(repo_cache.keys()):
            pkg_data = repo_cache[pkg_name]
            if isinstance(pkg_data, dict) and pkg_data.get('package_path', '') in ('', '.'):
                root_pkg_data = pkg_data
                root_pkg_name = pkg_name
            rel_res = cache.release_resources.get(pkg_name)
            entry = _extract_package_entry(
                pkg_name,
                pkg_data,
                rel_res=rel_res,
                release_version=release_version,
                repo_cache=repo_cache,
                dist=dist,
            )
            if entry is not None:
                packages[pkg_name] = entry

    if not packages and release_repo is not None:
        pkg_names = release_repo.package_names or []
        for pkg_name in sorted(pkg_names):
            rel_res = cache.release_resources.get(pkg_name)
            if not isinstance(rel_res, dict):
                continue
            default_path = '' if len(pkg_names) == 1 else pkg_name
            entry = _extract_package_entry(
                pkg_name,
                {'package_path': default_path},
                rel_res=rel_res,
                release_version=release_version,
                dist=dist,
            )
            if entry is not None:
                packages[pkg_name] = entry

    get_res_trunc = getattr(repo_cache, 'get_resource_truncation', None) if repo_cache is not None else None
    root_trunc_getter = (
        (lambda key: get_res_trunc(root_pkg_name, key))
        if root_pkg_name is not None and callable(get_res_trunc)
        else None
    )

    repo_readme, repo_readme_filename, repo_readme_truncation = _extract_doc_from_repo_metadata(
        repo_cache, 'readme', README_CANDIDATES, root_pkg_data=root_pkg_data
    )
    if repo_readme is None and root_pkg_data is not None:
        repo_readme, repo_readme_filename, repo_readme_truncation = _extract_doc_from_mapping(
            root_pkg_data,
            README_CANDIDATES,
            fallback_key='readme',
            truncation_getter=root_trunc_getter,
        )
    if repo_readme is None and len(packages) == 1:
        sole_pkg = next(iter(packages.values()))
        if sole_pkg.get('package_path', '') in ('', '.') and sole_pkg.get('readme'):
            repo_readme = sole_pkg['readme']
            repo_readme_filename = sole_pkg.get('readme_filename') or 'README.md'
            repo_readme_truncation = sole_pkg.get('readme_truncation')

    if repo_readme is not None:
        for pkg_entry in packages.values():
            if pkg_entry.get('package_path', '') in ('', '.') and not pkg_entry.get('readme'):
                pkg_entry['readme'] = repo_readme
                pkg_entry['readme_filename'] = repo_readme_filename or 'README.md'
                pkg_entry['readme_truncation'] = repo_readme_truncation

    repo_contributing, repo_contributing_filename, repo_contributing_truncation = _extract_doc_from_repo_metadata(
        repo_cache, 'contributing', CONTRIBUTING_CANDIDATES, root_pkg_data=root_pkg_data
    )
    if repo_contributing is None and root_pkg_data is not None:
        repo_contributing, repo_contributing_filename, repo_contributing_truncation = _extract_doc_from_mapping(
            root_pkg_data,
            CONTRIBUTING_CANDIDATES,
            fallback_key='contributing',
            truncation_getter=root_trunc_getter,
        )

    last_commit_time = None
    stars = None
    description = None
    tags = None
    ignored = False

    if repo_cache is not None:
        raw_commit_time = (
            repo_cache.last_commit_time()
            or repo_cache.get_metadata('pushed_at')
            or repo_cache.get_metadata('last_update_time')
        )
        last_commit_time = _format_commit_date(raw_commit_time)
        stars = repo_cache.stars()
        description = repo_cache.description()
        tags = repo_cache.tags()
        ignored = bool(
            repo_cache.get_metadata('ignored')
            or repo_cache.get_metadata('rosindex_ignore')
        )

    return {
        'repo_cache': repo_cache,
        'packages': packages,
        'last_commit_time': last_commit_time,
        'readme': repo_readme,
        'readme_filename': repo_readme_filename,
        'readme_truncation': repo_readme_truncation,
        'contributing': repo_contributing,
        'contributing_filename': repo_contributing_filename,
        'contributing_truncation': repo_contributing_truncation,
        'stars': stars,
        'description': description,
        'tags': tags,
        'ignored': ignored,
    }


def _merge_resolved_metadata(target_resolved, source_resolved):
    """Fill empty per-package metadata dicts in *target_resolved* from *source_resolved*."""
    if not isinstance(target_resolved, dict) or not isinstance(source_resolved, dict):
        return
    for os_name, src_vers in source_resolved.items():
        tgt_vers = target_resolved.get(os_name)
        if not isinstance(src_vers, dict) or not isinstance(tgt_vers, dict):
            continue
        for ver, src_insts in src_vers.items():
            tgt_insts = tgt_vers.get(ver)
            if not isinstance(src_insts, dict) or not isinstance(tgt_insts, dict):
                continue
            for inst_name, src_inst in src_insts.items():
                tgt_inst = tgt_insts.get(inst_name)
                if not isinstance(src_inst, dict) or not isinstance(tgt_inst, dict):
                    continue
                src_pkgs = src_inst.get('packages')
                tgt_pkgs = tgt_inst.get('packages')
                if not isinstance(src_pkgs, dict) or not isinstance(tgt_pkgs, dict):
                    continue
                for pkg_name, src_meta in src_pkgs.items():
                    if not isinstance(src_meta, dict) or not src_meta:
                        continue
                    tgt_meta = tgt_pkgs.get(pkg_name)
                    if not isinstance(tgt_meta, dict):
                        continue
                    if not tgt_meta:
                        tgt_pkgs[pkg_name] = copy.deepcopy(src_meta)
                    else:
                        for mk, mv in src_meta.items():
                            if (mk not in tgt_meta or not tgt_meta[mk]) and mv:
                                tgt_meta[mk] = mv


def _extract_rosdeps(loaded_by_distro, config):
    """Extract unified rosdep entries from Format 3 caches, newest distros first."""
    priority_distros = list(reversed(config.get('distros', []))) + list(
        reversed(config.get('old_distros', []))
    )
    for d in loaded_by_distro:
        if d not in priority_distros:
            priority_distros.append(d)

    priority_caches = []
    for distro in priority_distros:
        pair = loaded_by_distro.get(distro)
        if pair is None:
            continue
        cache, dist = pair
        res = getattr(cache, 'rosdep_resources', None)
        if isinstance(res, dict) and isinstance(res.get('keys'), dict) and res['keys']:
            priority_caches.append((distro, cache, dist))

    if not priority_caches:
        return {}

    _, primary_cache, primary_dist = priority_caches[0]
    primary_keys = primary_cache.rosdep_resources.get('keys') or {}

    rosdeps_out = {}
    for dep_name in sorted(primary_keys):
        entry = primary_keys[dep_name]
        if not isinstance(entry, dict):
            continue
        merged_resolved = copy.deepcopy(entry.get('resolved') or {})
        for _, sec_cache, _ in priority_caches[1:]:
            sec_entry = (sec_cache.rosdep_resources.get('keys') or {}).get(dep_name)
            if isinstance(sec_entry, dict):
                _merge_resolved_metadata(merged_resolved, sec_entry.get('resolved'))

        description = primary_dist.get_rosdep_description(
            dep_name, preferred_platforms=('debian', 'ubuntu')
        )
        if not description:
            for _, _, sec_dist in priority_caches[1:]:
                description = sec_dist.get_rosdep_description(
                    dep_name, preferred_platforms=('debian', 'ubuntu')
                )
                if description:
                    break

        rosdeps_out[dep_name] = {
            'raw': copy.deepcopy(entry.get('raw')),
            'resolved': merged_resolved,
            'description': description or '',
        }
    return rosdeps_out


def discover_repos(
    config, output_path, errors_path, index_url=None, rosdeps_path=None
):
    all_distros = list(config.get('distros', [])) + list(config.get('old_distros', []))
    unique_distros = list(dict.fromkeys(all_distros))
    resolved_index_url = index_url or config.get('rosdistro_index_url') or get_index_url()
    caches_by_distro = (
        generate_distribution_caches(
            resolved_index_url,
            dist_names=unique_distros,
            ignore_local=True,
            cache_only=True,
            output_dir=None,
        )
        if unique_distros
        else {}
    )

    errors = defaultdict(list)
    repos = {}
    loaded_by_distro = {}

    for distro in reversed(all_distros):
        repos[distro] = []
        cache = caches_by_distro[distro]
        generated_at = getattr(cache, 'generated_at', None)
        gen_suffix = f' (generated_at={generated_at})' if generated_at else ''
        print(f'processing discovery for rosdistro: {distro}{gen_suffix}')

        dist = get_extended_cached_distribution(
            None, distro, cache=cache, allow_lazy_load=False
        )
        loaded_by_distro[distro] = (cache, dist)

        for repo_name, repo in dist.repositories.items():
            try:
                extracted = _extract_repo_packages_and_docs(cache, dist, repo_name, repo)
                repo_cache = extracted['repo_cache']

                source_uri = None
                source_version = None
                source_type = None
                release_manifest_xml = None

                if repo.source_repository is not None:
                    source_uri = str(repo.source_repository.url)
                    source_type = str(repo.source_repository.type)
                    source_version = _resolve_version(
                        repo.source_repository.version, repo_cache=repo_cache
                    )
                elif repo.doc_repository is not None:
                    source_uri = str(repo.doc_repository.url)
                    source_type = str(repo.doc_repository.type)
                    source_version = _resolve_version(
                        repo.doc_repository.version, repo_cache=repo_cache
                    )
                elif repo.release_repository is not None:
                    source_uri = str(repo.release_repository.url)
                    source_type = str(repo.release_repository.type)
                    source_version = _get_release_repo_version(
                        repo.release_repository, repo_cache=repo_cache
                    )
                    release_manifest_xml = _get_cached_release_manifest(
                        dist, repo.release_repository
                    )
                else:
                    raise IndexException(
                        f'No source, doc, or release information for repo: {repo_name} '
                        f'in rosdistro cache for {distro}'
                    )

                repos[distro].append({
                    'name': repo_name,
                    'type': source_type,
                    'uri': source_uri,
                    'version': source_version,
                    'release': repo.release_repository is not None,
                    'status': repo.status,
                    'manifest': release_manifest_xml,
                    'last_commit_time': extracted['last_commit_time'],
                    'readme': extracted['readme'],
                    'readme_filename': extracted['readme_filename'],
                    'readme_truncation': extracted['readme_truncation'],
                    'contributing': extracted['contributing'],
                    'contributing_filename': extracted['contributing_filename'],
                    'contributing_truncation': extracted['contributing_truncation'],
                    'stars': extracted['stars'],
                    'description': extracted['description'],
                    'tags': extracted['tags'],
                    'ignored': extracted['ignored'],
                    'packages': extracted['packages'],
                })
            except IndexException as e:
                print(f'repo_name: {repo_name} error: {e}')
                errors[repo_name].append(e.to_dict())

        for repo_name, fail_entry in sorted((cache.failed_source_repos or {}).items()):
            if not isinstance(fail_entry, dict):
                continue
            failure_kind = 'permanent' if fail_entry.get('permanent') else 'transient'
            msg_parts = [f'[{distro}] Source repository crawl {failure_kind} failure']
            if fail_entry.get('error'):
                msg_parts.append(str(fail_entry['error']))
            details = []
            if fail_entry.get('url'):
                details.append(f"url={fail_entry['url']}")
            if fail_entry.get('version'):
                details.append(f"version={fail_entry['version']}")
            if fail_entry.get('failed_at'):
                details.append(f"failed_at={fail_entry['failed_at']}")
            msg = ': '.join(msg_parts)
            if details:
                msg = f"{msg} ({', '.join(details)})"
            errors[repo_name].append({
                'msg': msg,
                'repo_id': f'{distro}/{repo_name}',
            })

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(errors_path)), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(repos, f, indent=2)
    with open(errors_path, 'w', encoding='utf-8') as f:
        json.dump(dict(errors), f, indent=2)

    rosdeps = None
    if rosdeps_path:
        rosdeps = _extract_rosdeps(loaded_by_distro, config)
        os.makedirs(os.path.dirname(os.path.abspath(rosdeps_path)), exist_ok=True)
        with open(rosdeps_path, 'w', encoding='utf-8') as f:
            json.dump(rosdeps, f, indent=2, sort_keys=True)
        print(f'Wrote {len(rosdeps)} rosdeps to {rosdeps_path}')

    print('Completed repo discovery')
    return repos, dict(errors)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description='Discover ROS repos into discovery.json')
    parser.add_argument(
        '--config',
        default=','.join(DEFAULT_CONFIG),
        help='Comma-separated list of YAML configuration files (default: _config.yml,index.yml)',
    )
    parser.add_argument(
        '--path',
        default=None,
        help=(
            'Path to save discovery results '
            f'(defaults to discovery_results in config or {DISCOVERY_RESULTS})'
        ),
    )
    parser.add_argument(
        '--errors',
        default=None,
        help=(
            'Path to save discovery errors '
            f'(defaults to discovery_errors in config or {DISCOVERY_ERRORS})'
        ),
    )
    parser.add_argument(
        '--rosdeps',
        default=None,
        help=(
            'Path to save rosdep results '
            f'(defaults to rosdep_results in config or {ROSDEP_RESULTS})'
        ),
    )
    parser.add_argument(
        '--index-url',
        default=None,
        help='Override rosdistro index URL (defaults to rosdistro_index_url in config or get_index_url())',
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    config = {}
    for file_name in [c.strip() for c in args.config.split(',') if c.strip()]:
        with open(file_name, 'r', encoding='utf-8') as f:
            file_obj = yaml.safe_load(f) or {}
            config.update(file_obj)

    config['distros'] = (config.get('ros2_distros') or []) + (config.get('ros_distros') or [])
    config['old_distros'] = (config.get('old_ros2_distros') or []) + (
        config.get('old_ros_distros') or []
    )
    output_path = args.path or config.get('discovery_results') or DISCOVERY_RESULTS
    errors_path = args.errors or config.get('discovery_errors') or DISCOVERY_ERRORS
    rosdeps_path = args.rosdeps or config.get('rosdep_results') or ROSDEP_RESULTS
    index_url = args.index_url or config.get('rosdistro_index_url') or get_index_url()
    discover_repos(
        config,
        output_path,
        errors_path,
        index_url=index_url,
        rosdeps_path=rosdeps_path,
    )


if __name__ == '__main__':
    sys.exit(main())
