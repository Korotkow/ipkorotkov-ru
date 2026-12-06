# имя автора "admin" в мета-строке статей (href -> /author/admin/) и на странице автора
AUTHOR_RE = re.compile(r'(<a href="(?:\.\./)*author/admin/index\.html"\s*>\s{0,120})admin(\s*</a>)')