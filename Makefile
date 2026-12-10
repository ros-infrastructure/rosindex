site_path ?= _site

devel_config_file=_config_devel.yml

cache_dir ?= _cache
devel_cache_dir ?= _cache_devel
plugins_data_dir=_plugins_data

config_file=_config.yml
index_file=index.yml
update_config=_config/update.yml
scrape_config=_config/scrape.yml
search_config=_config/search_index.yml

.DEFAULT_GOAL := build
.PHONY: build discover test-discover test-discovery \
        update scrape search-index serve test-serve test-build \
        clean-sources clean-cache clean-cache-devel clean \
        update-rosdistro

CONFIG_FILES ?= $(config_file),$(index_file)
DEVEL_CONFIG_FILES ?= $(config_file),$(index_file),$(devel_config_file)

ROSDISTRO_INDEX_URL ?=
ROSDISTRO_INDEX_URL_ARG = $(if $(ROSDISTRO_INDEX_URL),--index-url=$(ROSDISTRO_INDEX_URL))
DISCOVERY_SCRIPT = _scripts/discovery.py
DISCOVERY_RESULTS = _artifacts/discovery.json
DISCOVERY_ERRORS = _artifacts/discovery_errors.json
ROSDEP_RESULTS = _artifacts/rosdeps.json
DEVEL_DISCOVERY_RESULTS = _artifacts/discovery_devel.json
DEVEL_DISCOVERY_ERRORS = _artifacts/discovery_errors_devel.json
DEVEL_ROSDEP_RESULTS = _artifacts/rosdeps_devel.json

ROSDISTRO_ENV = _artifacts/rosdistro_env
ROSDISTRO_REPO ?= https://github.com/ros-infrastructure/rosdistro.git
ROSDISTRO_REF ?= extended_cache_refactor
ROSDISTRO_SPEC = rosdistro @ git+$(ROSDISTRO_REPO)@$(ROSDISTRO_REF)

$(ROSDISTRO_ENV):
	python3 -m venv $(ROSDISTRO_ENV)
	$(ROSDISTRO_ENV)/bin/python -m pip install "$(ROSDISTRO_SPEC)"

update-rosdistro: $(ROSDISTRO_ENV)
	$(ROSDISTRO_ENV)/bin/python -m pip install --upgrade --force-reinstall "$(ROSDISTRO_SPEC)"

test-discovery: $(ROSDISTRO_ENV)
	$(ROSDISTRO_ENV)/bin/python -m unittest discover -s _scripts -p "test_*.py" -v

$(DISCOVERY_RESULTS): $(ROSDISTRO_ENV)
	@echo "Rebuild discovery file that contains discovered repos"
	$(ROSDISTRO_ENV)/bin/python $(DISCOVERY_SCRIPT) --config=$(CONFIG_FILES) --path=$(DISCOVERY_RESULTS) --errors=$(DISCOVERY_ERRORS) --rosdeps=$(ROSDEP_RESULTS) $(ROSDISTRO_INDEX_URL_ARG)

$(DEVEL_DISCOVERY_RESULTS): $(ROSDISTRO_ENV)
	@echo "Rebuild discovery file that contains discovered repos (devel config)"
	$(ROSDISTRO_ENV)/bin/python $(DISCOVERY_SCRIPT) --config=$(DEVEL_CONFIG_FILES) --path=$(DEVEL_DISCOVERY_RESULTS) --errors=$(DEVEL_DISCOVERY_ERRORS) --rosdeps=$(DEVEL_ROSDEP_RESULTS) $(ROSDISTRO_INDEX_URL_ARG)

discover: $(ROSDISTRO_ENV)
	@echo "Rebuild discovery file that contains discovered repos"
	$(ROSDISTRO_ENV)/bin/python $(DISCOVERY_SCRIPT) --config=$(CONFIG_FILES) --path=$(DISCOVERY_RESULTS) --errors=$(DISCOVERY_ERRORS) --rosdeps=$(ROSDEP_RESULTS) $(ROSDISTRO_INDEX_URL_ARG)

test-discover: $(ROSDISTRO_ENV)
	@echo "Rebuild discovery file that contains discovered repos (devel config)"
	$(ROSDISTRO_ENV)/bin/python $(DISCOVERY_SCRIPT) --config=$(DEVEL_CONFIG_FILES) --path=$(DEVEL_DISCOVERY_RESULTS) --errors=$(DEVEL_DISCOVERY_ERRORS) --rosdeps=$(DEVEL_ROSDEP_RESULTS) $(ROSDISTRO_INDEX_URL_ARG)

build: discover
	bundle exec jekyll build --verbose --trace -d $(site_path) --config=$(CONFIG_FILES)

update:
	bundle exec jekyll build --verbose --trace -d $(site_path) --config=$(CONFIG_FILES),$(update_config)

scrape:
	bundle exec jekyll build --verbose --trace -d $(site_path) --config=$(CONFIG_FILES),$(scrape_config)

search-index:
	bundle exec jekyll build --verbose --trace -d $(site_path) --config=$(CONFIG_FILES),$(search_config)

serve:
	bundle exec jekyll serve --host 0.0.0.0 --no-watch --trace -d $(site_path) --config=$(CONFIG_FILES) --skip-initial-build

test-serve:
	bundle exec jekyll serve --host 0.0.0.0 --no-watch --trace -d $(site_path) --config=$(DEVEL_CONFIG_FILES) --skip-initial-build

test-build: test-discover
	bundle exec jekyll build --verbose --trace -d $(site_path) --config=$(DEVEL_CONFIG_FILES)

clean-sources:
	rm -rf $(plugins_data_dir)
	rm -rf _remotes

clean-cache:
	rm -rf $(cache_dir) $(devel_cache_dir)

clean-cache-devel:
	rm -rf $(devel_cache_dir)

clean: clean-cache clean-sources

