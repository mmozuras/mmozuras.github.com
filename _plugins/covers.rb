# GitHub Pages uses the committed files. Generate them during local macOS builds.
require "fileutils"
require "tempfile"

Jekyll::Hooks.register :site, :post_read do |site|
  next unless File.executable?("/usr/bin/sips")

  covers = site.posts.docs.map { |post| post.data["background"] }
  covers << site.pages.find { |page| page.url == "/" }&.data&.fetch("background", nil)
  covers.compact.uniq.each do |name|
    next unless name.match?(/\A[\w -]+\z/)

    file = "#{name}.jpg"
    dir = "/assets/images/small"
    source = site.in_source_dir("assets/images", file)
    target = site.in_source_dir(dir, file)
    next unless File.file?(source)
    next if File.exist?(target) && File.mtime(target) >= File.mtime(source)

    Tempfile.create(["cover", ".jpg"]) do |tmp|
      system("/usr/bin/sips", "--resampleWidth", "960", "-s", "formatOptions",
             "78", source, "--out", tmp.path, out: File::NULL, exception: true)
      next if File.exist?(target) && FileUtils.compare_file(tmp.path, target)
      next if !File.exist?(target) && File.size(tmp.path) >= File.size(source)

      FileUtils.mkdir_p(File.dirname(target))
      site.static_files << Jekyll::StaticFile.new(site, site.source, dir, file) unless File.exist?(target)
      FileUtils.cp(tmp.path, target)
    end
  end
end
