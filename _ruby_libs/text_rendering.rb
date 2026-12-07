# Tools for rendering of markdown and rst documents

require 'addressable'
require 'nokogiri'
require 'pandoc-ruby'

# Converts RST to Markdown
def rst_to_md(rst)
  begin
    # For some reason, Pandoc is converting UTF-8 into ASCII which then kills kramdown
    return PandocRuby.convert(rst, :from => :rst, :to => :markdown).force_encoding(Encoding::UTF_8)
  rescue Exception => e
    return "Could not convert RST to MD: "+e.to_s
  end
end

# Modifies markdown local links so that they link to github user content
def fix_local_links(text, raw_uri, browse_uri)
  readme_doc = Nokogiri::HTML(text)
  readme_doc.css("img[src]").each do |img|
    begin
      unless Addressable::URI.parse(img['src']).absolute?
        img['src'] = raw_uri + "/" + img['src']
      end
    rescue Addressable::URI::InvalidURIError
      puts " --- WARNING: Markdown image link is ill-formed and had to be disabled: #{img['src'].to_s}".yellow
      # If alt is defined displays it, removing the img otherwise
      unless img['alt'].nil? || img['alt'].empty?
        img.replace(img['alt'])
      else
        img.remove
      end
    end
  end
  readme_doc.css("a[href]").each do |a|
    begin
      unless Addressable::URI.parse(a['href']).absolute?
        a['href'] = browse_uri + "/" + a['href']
      end
    rescue Addressable::URI::InvalidURIError
      puts " --- WARNING: Markdown link is ill-formed and had to be disabled: #{a['href'].to_s}".yellow
      # Removes the ill-formed href leaving the only base word
      a.replace(a.content)
    end
  end
  readme_doc.at('body').inner_html
end

# Renders markdown to html (and apply some required tweaks)
def render_md(site, readme)
  begin
    # Get the markdown converter
    mdconverter = if site.respond_to?(:find_converter_instance)
                    site.find_converter_instance(Jekyll::Converters::Markdown)
                  else
                    site.getConverterImpl(Jekyll::Converters::Markdown)
                  end
    readme.gsub! "```","\n```"
    readme.gsub! '```shell','```bash'
    return mdconverter.convert(readme)
  rescue Exception =>e
    return 'Could not convert readme: <pre>'+e.to_s+'</pre>'
  end
end


def render_cached_doc(site, content, file_name, raw_uri, browse_uri, truncation: nil)
  if content.nil? || content.to_s.empty?
    return nil, nil
  end

  file_name = (file_name || 'README.md').to_s
  raw_text = content.to_s.dup.force_encoding(Encoding::UTF_8)
  max_lines = site.config['max_embedded_content_lines'] ? site.config['max_embedded_content_lines'].to_i : 0
  is_plain_text = false
  locally_truncated = false

  case File.extname(file_name).downcase
  when '.md', '.markdown'
    file_md = raw_text
  when '.rst'
    file_md = rst_to_md(raw_text)
  else
    is_plain_text = true
    raw_lines = raw_text.lines
    if max_lines > 0 && raw_lines.size > max_lines
      file_md = "```\n" + raw_lines.take(max_lines).join.chomp + "\n```"
      locally_truncated = true
    else
      file_md = "```\n" + raw_text.chomp + "\n```"
    end
  end

  unless is_plain_text
    lines = file_md.lines
    if max_lines > 0 && lines.size > max_lines
      file_md = lines.take(max_lines).join
      locally_truncated = true
    end
  end

  kept_lines = nil
  total_lines = nil
  if truncation.is_a?(Hash) && !truncation['kept_lines'].nil? && !truncation['total_lines'].nil?
    k = truncation['kept_lines'].to_i
    t = truncation['total_lines'].to_i
    if t > k
      kept_lines = k
      total_lines = t
    end
  end

  full_file_url = browse_uri.to_s.chomp('/') + '/' + file_name.sub(/\A\/+/, '')

  if locally_truncated
    file_md += "\n" unless file_md.end_with?("\n")
    if total_lines && total_lines > max_lines
      file_md += "\nFile truncated at #{max_lines} of #{total_lines} lines ([see the full file](#{full_file_url}))"
    else
      file_md += "\nFile truncated at #{max_lines} lines [see the full file](#{full_file_url})"
    end
  elsif total_lines
    file_md += "\n\nFile truncated at #{kept_lines} of #{total_lines} lines ([see the full file](#{full_file_url}))"
  elsif file_md =~ /\ATruncated content at \d+ of \d+ lines\z/ || file_md =~ /\nTruncated content at \d+ of \d+ lines\z/
    file_md += " ([see the full file](#{full_file_url}))"
  end

  file_html = render_md(site, file_md)
  file_html = '<div class="rendered-markdown">' + file_html + "</div>"
  file_rendered = fix_local_links(file_html, raw_uri, browse_uri)

  return file_rendered, file_md
end

def get_text_from_html(html)
  return Nokogiri::HTML(html).text
end
