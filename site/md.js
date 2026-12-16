// Small Markdown renderer for the day pages. Covers what the day template uses:
// headings, paragraphs, tables, fenced code, lists, blockquotes, rules, links,
// bold, inline code. Everything is escaped before inline formatting is applied.
(function () {
  const escapeHtml = (s) =>
    s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  function safeUrl(url, baseDir) {
    const u = url.trim();
    if (/^(https?:|mailto:)/i.test(u)) return { href: u, external: true };
    if (/^[a-z][a-z0-9+.-]*:/i.test(u)) return null; // other schemes are dropped
    if (u.startsWith("#")) return { href: u, external: false };
    return { href: baseDir + u, external: false, relative: u };
  }

  function inline(text, baseDir) {
    const codes = [];
    let s = text.replace(/`([^`]+)`/g, (_, c) => {
      codes.push(`<code>${escapeHtml(c)}</code>`);
      return `\u0000${codes.length - 1}\u0000`;
    });
    s = escapeHtml(s);
    s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, label, url) => {
      const link = safeUrl(url.replace(/&amp;/g, "&"), baseDir);
      if (!link) return label;
      const dayLink = link.relative && /(^|\/)(\d\d-[a-z0-9-]+)\/README\.md$/.exec(link.relative);
      if (dayLink) return `<a href="#/day/${dayLink[2]}">${label}</a>`;
      const attrs = link.external ? ' target="_blank" rel="noopener"' : "";
      return `<a href="${escapeHtml(link.href)}"${attrs}>${label}</a>`;
    });
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/(^|[\s(])\*([^*\s][^*]*)\*(?=[\s).,;:]|$)/g, "$1<em>$2</em>");
    s = s.replace(/(^|[\s(])(https?:\/\/[^\s<)]+[^\s<).,;:])/g, '$1<a href="$2" target="_blank" rel="noopener">$2</a>');
    return s.replace(/\u0000(\d+)\u0000/g, (_, i) => codes[Number(i)]);
  }

  const splitRow = (line) =>
    line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());

  function render(markdown, baseDir = "") {
    const lines = markdown.replace(/\r\n/g, "\n").split("\n");
    const out = [];
    let i = 0;
    const isBlockStart = (l) =>
      /^(#{1,6}\s|```|>|\s*[-*]\s|\s*\d+\.\s|\|)/.test(l) || /^---+\s*$/.test(l);

    while (i < lines.length) {
      const line = lines[i];
      if (!line.trim()) { i++; continue; }

      if (line.startsWith("```")) {
        const lang = line.slice(3).trim();
        const body = [];
        i++;
        while (i < lines.length && !lines[i].startsWith("```")) body.push(lines[i++]);
        i++;
        out.push(`<pre data-lang="${escapeHtml(lang)}"><code>${escapeHtml(body.join("\n"))}</code></pre>`);
        continue;
      }

      const heading = /^(#{1,6})\s+(.*)$/.exec(line);
      if (heading) {
        const level = heading[1].length;
        out.push(`<h${level}>${inline(heading[2], baseDir)}</h${level}>`);
        i++;
        continue;
      }

      if (/^---+\s*$/.test(line)) { out.push("<hr>"); i++; continue; }

      if (line.startsWith(">")) {
        const body = [];
        while (i < lines.length && lines[i].startsWith(">")) body.push(lines[i++].replace(/^>\s?/, ""));
        out.push(`<blockquote>${inline(body.join(" "), baseDir)}</blockquote>`);
        continue;
      }

      if (line.trim().startsWith("|") && i + 1 < lines.length && /^\s*\|?[\s:|-]+\|[\s:|-]*$/.test(lines[i + 1])) {
        const head = splitRow(line);
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].trim().startsWith("|")) rows.push(splitRow(lines[i++]));
        const hasHead = head.some((c) => c);
        const thead = hasHead
          ? `<thead><tr>${head.map((c) => `<th>${inline(c, baseDir)}</th>`).join("")}</tr></thead>`
          : "";
        const tbody = rows
          .map((r) => `<tr>${r.map((c, k) => (!hasHead && k === 0 ? `<th scope="row">${inline(c, baseDir)}</th>` : `<td>${inline(c, baseDir)}</td>`)).join("")}</tr>`)
          .join("");
        out.push(`<div class="table-wrap"><table>${thead}<tbody>${tbody}</tbody></table></div>`);
        continue;
      }

      const listMatch = /^\s*([-*]|\d+\.)\s+/.exec(line);
      if (listMatch) {
        const ordered = /\d/.test(listMatch[1]);
        const items = [];
        while (i < lines.length) {
          const m = /^(\s*)([-*]|\d+\.)\s+(.*)$/.exec(lines[i]);
          if (m) {
            items.push({ indent: m[1].length, text: m[3] });
            i++;
          } else if (lines[i].trim() && /^\s{2,}/.test(lines[i]) && items.length) {
            items[items.length - 1].text += " " + lines[i].trim();
            i++;
          } else break;
        }
        const tag = ordered ? "ol" : "ul";
        let html = `<${tag}>`;
        let open = false;
        let nested = false;
        for (const item of items) {
          const text = inline(item.text.replace(/^\[( |x)\]\s/, (_, c) => (c === "x" ? "☑ " : "☐ ")), baseDir);
          if (item.indent >= 2 && open) {
            if (!nested) { html += "<ul>"; nested = true; }
            html += `<li>${text}</li>`;
          } else {
            if (nested) { html += "</ul>"; nested = false; }
            if (open) html += "</li>";
            html += `<li>${text}`;
            open = true;
          }
        }
        if (nested) html += "</ul>";
        if (open) html += "</li>";
        out.push(html + `</${tag}>`);
        continue;
      }

      const para = [line];
      i++;
      while (i < lines.length && lines[i].trim() && !isBlockStart(lines[i])) para.push(lines[i++]);
      out.push(`<p>${para.map((p) => inline(p, baseDir)).join("<br>")}</p>`);
    }
    return out.join("\n");
  }

  window.renderMarkdown = render;
})();
