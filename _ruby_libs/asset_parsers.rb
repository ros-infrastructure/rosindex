
require 'rexml/document'
require 'rexml/xpath'

def parse_launch_xml(launch_xml, relpath)
  dputs " ---- Parsing launchfile: #{relpath}"

  doc = REXML::Document.new(launch_xml.to_s)

  return {
    'relpath' => relpath,
    'comment' => if doc.comments.length > 0 then doc.comments[0].to_s else '' end,
    'args' => REXML::XPath.each(doc, '//arg').map {|e| e.attributes},
    'includes' => REXML::XPath.each(doc, '//include').map {|e| e.attributes},
    'nodes' => REXML::XPath.each(doc, '//node').map {|e| e.attributes}
  }
end

def _normalize_launch_args(raw_args)
  return [] unless raw_args.is_a?(Array)
  raw_args.filter_map do |a|
    next unless a.is_a?(Hash)
    arg_desc = a['description'] || a['doc']
    entry = {
      'name' => a['name'].to_s,
      'default' => a['default'],
      'description' => arg_desc,
      'doc' => arg_desc
    }
    entry['choices'] = a['choices'] if a['choices'].is_a?(Array)
    entry
  end
end

def _normalize_launch_nodes(raw_nodes)
  return [] unless raw_nodes.is_a?(Array)
  raw_nodes.filter_map do |n|
    next unless n.is_a?(Hash)
    {
      'package' => n['package'],
      'executable' => n['executable'],
      'plugin' => n['plugin'],
      'name' => n['name']
    }
  end
end

def _safe_parse_launch_xml(content, relpath, errors_list = nil)
  parse_launch_xml(content, relpath)
rescue Exception => e
  if errors_list
    msg = "Failed to parse launchfile #{relpath}: #{e}"
    errors_list << (defined?(IndexException) ? IndexException.new(msg) : msg)
  end
  {'relpath' => relpath, 'comment' => '', 'args' => [], 'includes' => [], 'nodes' => []}
end

def extract_launch_data(launch_files, launch_summaries = nil, errors_list = nil)
  if launch_summaries.is_a?(Array) && errors_list.nil?
    errors_list = launch_summaries
    launch_summaries = nil
  end

  summaries = launch_summaries.is_a?(Hash) ? launch_summaries : {}
  inline_xml = {}
  legacy_items = {}
  ordered_paths = []

  if launch_files.is_a?(Hash)
    launch_files.each do |relpath, content|
      rel = relpath.to_s.tr('\\', '/').sub(/\A\/+/, '')
      ordered_paths << rel unless ordered_paths.include?(rel)
      inline_xml[rel] = content if content.is_a?(String) && !content.empty?
    end
  elsif launch_files.is_a?(Array)
    launch_files.each do |item|
      if item.is_a?(Hash)
        rel = (item['relpath'] || item['path'] || '').to_s.tr('\\', '/').sub(/\A\/+/, '')
        ordered_paths << rel unless ordered_paths.include?(rel)
        if item['content'].is_a?(String) && !item['content'].empty?
          inline_xml[rel] = item['content']
        else
          legacy_items[rel] = item
        end
      else
        rel = item.to_s.tr('\\', '/').sub(/\A\/+/, '')
        ordered_paths << rel unless ordered_paths.include?(rel)
      end
    end
  end

  unless summaries.empty?
    summaries.each_key do |relpath|
      rel = relpath.to_s.tr('\\', '/').sub(/\A\/+/, '')
      ordered_paths << rel unless ordered_paths.include?(rel)
    end
    ordered_paths.sort!
  end

  return [] if ordered_paths.empty?

  ordered_paths.map do |relpath|
    summary = summaries[relpath]
    if summary.is_a?(Hash)
      desc = summary['description'].to_s
      {
        'relpath' => relpath,
        'format' => summary['format'],
        'comment' => desc,
        'description' => desc,
        'args' => _normalize_launch_args(summary['args']),
        'nodes' => _normalize_launch_nodes(summary['nodes']),
        'includes' => (summary['includes'] || []).map(&:to_s)
      }
    elsif inline_xml.key?(relpath)
      _safe_parse_launch_xml(inline_xml[relpath], relpath, errors_list)
    elsif legacy_items.key?(relpath)
      item = legacy_items[relpath]
      {
        'relpath' => relpath,
        'comment' => item['comment'] || '',
        'args' => item['args'] || [],
        'includes' => item['includes'] || [],
        'nodes' => item['nodes'] || []
      }
    else
      {'relpath' => relpath, 'comment' => '', 'args' => [], 'includes' => [], 'nodes' => []}
    end
  end
end

def _normalize_plugin_relpath(raw_path, package_name = nil, plugin_definitions = nil)
  rel = raw_path.to_s.strip.tr('\\', '/')
  rel = rel.sub(/\A\$\{prefix\}\/?/, '').sub(/\A\.\//, '').sub(/\A\/+/, '')
  return nil if rel.empty?

  if plugin_definitions.is_a?(Hash) && !plugin_definitions.key?(rel) && package_name && !package_name.to_s.empty?
    share_prefix = "share/#{package_name}/"
    if rel.start_with?(share_prefix)
      trimmed = rel[share_prefix.length..]
      return trimmed if trimmed && !trimmed.empty? && plugin_definitions.key?(trimmed)
    end
  end
  rel
end

def _lookup_plugin_xml(relpath, raw_key, plugin_definitions, package_name = nil)
  return nil unless plugin_definitions.is_a?(Hash)
  [relpath, raw_key].compact.each do |k|
    val = plugin_definitions[k]
    return val if val.is_a?(String) && !val.strip.empty?
  end
  if package_name && !package_name.to_s.empty?
    share_key = "share/#{package_name}/#{relpath}"
    val = plugin_definitions[share_key]
    return val if val.is_a?(String) && !val.strip.empty?
  end
  nil
end

def _parse_plugin_classes(xml_content, relpath, errors_list = nil)
  return [] unless xml_content.is_a?(String) && !xml_content.strip.empty?

  doc = REXML::Document.new(xml_content)
  REXML::XPath.each(doc, '//class').map do |cls|
    cls_name = cls.attributes['name']&.strip
    cls_type = cls.attributes['type']&.strip
    base_type = cls.attributes['base_class_type']&.strip
    desc_elem = cls.elements['description']
    desc = desc_elem ? desc_elem.texts.map(&:value).join(' ').strip.gsub(/\s+/, ' ') : ''
    {
      'name' => (cls_name && !cls_name.empty?) ? cls_name : nil,
      'type' => (cls_type && !cls_type.empty?) ? cls_type : nil,
      'base_class_type' => (base_type && !base_type.empty?) ? base_type : nil,
      'description' => desc.empty? ? nil : desc
    }
  end
rescue Exception => e
  if errors_list
    msg = "Failed to parse plugin definition #{relpath}: #{e}"
    errors_list << (defined?(IndexException) ? IndexException.new(msg) : msg)
  end
  []
end

def extract_plugin_data(manifest_doc, plugin_definitions = nil, package_name = nil, errors_list = nil)
  defs = plugin_definitions.is_a?(Hash) ? plugin_definitions : {}
  by_file = {}

  if manifest_doc
    REXML::XPath.each(manifest_doc, '//export/*[@plugin]').each do |e|
      raw_attr = e.attributes['plugin']
      relpath = _normalize_plugin_relpath(raw_attr, package_name, defs)
      next unless relpath
      next if by_file.key?(relpath)

      xml_content = _lookup_plugin_xml(relpath, raw_attr, defs, package_name)
      by_file[relpath] = {
        'name' => e.name,
        'file' => relpath,
        'classes' => _parse_plugin_classes(xml_content, relpath, errors_list)
      }
    end
  end

  defs.keys.sort.each do |raw_key|
    relpath = _normalize_plugin_relpath(raw_key, package_name, defs)
    next unless relpath
    next if by_file.key?(relpath)

    xml_content = _lookup_plugin_xml(relpath, raw_key, defs, package_name)
    by_file[relpath] = {
      'name' => File.basename(relpath),
      'file' => relpath,
      'classes' => _parse_plugin_classes(xml_content, relpath, errors_list)
    }
  end

  by_file.values
end

