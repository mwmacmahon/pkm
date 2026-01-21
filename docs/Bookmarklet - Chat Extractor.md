# Bookmarklet - Chat Extractor

Extracts Claude web conversations with structured message delimiters for processing by `process-intake.py`.

---

## Current Version (v2 - Markdown Preserving)

Preserves formatting: **bold**, *italic*, `inline code`, code blocks with language, bullet lists, numbered lists, headings, links, tables, blockquotes, and horizontal rules. Copies directly to clipboard.

### How to Use

1. Create a new bookmark in your browser
2. Name it something like "Extract Claude Chat"
3. Paste the minified version below as the URL
4. Navigate to a Claude conversation
5. Click the bookmark
6. Content is copied to clipboard (alert confirms)
7. Paste into a file in `projects/[name]/intake/`

### Minified (copy entire line as bookmark URL)

```javascript
javascript:(function(){function h(e){let r='';for(const n of e.childNodes){if(n.nodeType===3)r+=n.textContent;else if(n.nodeType===1){const t=n.tagName.toLowerCase(),i=h(n);switch(t){case'strong':case'b':r+=`**${i}**`;break;case'em':case'i':r+=`*${i}*`;break;case'code':r+=n.parentElement?.tagName.toLowerCase()==='pre'?i:`\`${i}\``;break;case'pre':const l=n.querySelector('code')?.className.match(/language-(\w+)/);r+=`\n\`\`\`${l?l[1]:''}\n${i}\n\`\`\`\n`;break;case'li':const p=n.parentElement?.tagName.toLowerCase();r+=p==='ol'?`${Array.from(n.parentElement.children).indexOf(n)+1}. ${i}\n`:`- ${i}\n`;break;case'p':r+=`${i}\n\n`;break;case'br':r+='\n';break;case'h1':r+=`# ${i}\n\n`;break;case'h2':r+=`## ${i}\n\n`;break;case'h3':r+=`### ${i}\n\n`;break;case'h4':r+=`#### ${i}\n\n`;break;case'a':r+=`[${i}](${n.getAttribute('href')})`;break;case'tr':r+='| '+i+'\n';break;case'th':case'td':r+=i.replace(/\|/g,'\\|')+' | ';break;case'hr':r+='\n---\n';break;default:r+=i}}}return r}const m=Array.from(document.querySelectorAll('[data-test-render-count]')).map((e,i)=>{const u=e.querySelector('[data-message-author-role="user"]')!==null;const a=e.querySelector('[data-message-author-role="assistant"]')!==null;return`=== MESSAGE ${i} | ${u?'USER':(a?'ASSISTANT':'UNKNOWN')} ===\n${h(e).trim()}`});navigator.clipboard.writeText(m.join('\n\n')).then(()=>alert(`Copied ${m.length} messages!`)).catch(()=>prompt('Copy:',m.join('\n\n')))})();
```

### Full Version (readable)

```javascript
(function() {
    // Convert HTML element to markdown-ish text
    function htmlToMarkdown(el) {
        let result = '';

        for (const node of el.childNodes) {
            if (node.nodeType === Node.TEXT_NODE) {
                result += node.textContent;
            } else if (node.nodeType === Node.ELEMENT_NODE) {
                const tag = node.tagName.toLowerCase();
                const inner = htmlToMarkdown(node);

                switch(tag) {
                    case 'strong':
                    case 'b':
                        result += `**${inner}**`;
                        break;
                    case 'em':
                    case 'i':
                        result += `*${inner}*`;
                        break;
                    case 'code':
                        // Check if it's inline or block
                        if (node.parentElement?.tagName.toLowerCase() === 'pre') {
                            result += inner;
                        } else {
                            result += `\`${inner}\``;
                        }
                        break;
                    case 'pre':
                        // Code block - try to get language from class
                        const codeEl = node.querySelector('code');
                        const langClass = codeEl?.className.match(/language-(\w+)/);
                        const lang = langClass ? langClass[1] : '';
                        result += `\n\`\`\`${lang}\n${inner}\n\`\`\`\n`;
                        break;
                    case 'ul':
                        result += '\n' + inner;
                        break;
                    case 'ol':
                        result += '\n' + inner;
                        break;
                    case 'li':
                        // Check if parent is ol or ul
                        const parent = node.parentElement?.tagName.toLowerCase();
                        if (parent === 'ol') {
                            const idx = Array.from(node.parentElement.children).indexOf(node) + 1;
                            result += `${idx}. ${inner}\n`;
                        } else {
                            result += `- ${inner}\n`;
                        }
                        break;
                    case 'p':
                        result += `${inner}\n\n`;
                        break;
                    case 'br':
                        result += '\n';
                        break;
                    case 'h1':
                        result += `# ${inner}\n\n`;
                        break;
                    case 'h2':
                        result += `## ${inner}\n\n`;
                        break;
                    case 'h3':
                        result += `### ${inner}\n\n`;
                        break;
                    case 'h4':
                        result += `#### ${inner}\n\n`;
                        break;
                    case 'a':
                        const href = node.getAttribute('href');
                        result += `[${inner}](${href})`;
                        break;
                    case 'blockquote':
                        result += inner.split('\n').map(l => `> ${l}`).join('\n') + '\n';
                        break;
                    case 'table':
                    case 'thead':
                    case 'tbody':
                        result += inner;
                        break;
                    case 'tr':
                        result += '| ' + inner + '\n';
                        break;
                    case 'th':
                    case 'td':
                        result += inner.replace(/\|/g, '\\|') + ' | ';
                        break;
                    case 'hr':
                        result += '\n---\n';
                        break;
                    case 'div':
                    case 'span':
                    case 'section':
                    case 'article':
                        result += inner;
                        break;
                    default:
                        result += inner;
                }
            }
        }

        return result;
    }

    const messages = Array.from(document.querySelectorAll('[data-test-render-count]')).map((msg, i) => {
        const isUser = msg.querySelector('[data-message-author-role="user"]') !== null;
        const isAssistant = msg.querySelector('[data-message-author-role="assistant"]') !== null;
        const role = isUser ? 'USER' : (isAssistant ? 'ASSISTANT' : 'UNKNOWN');

        // Get the actual content area
        const content = htmlToMarkdown(msg);

        return `=== MESSAGE ${i} | ${role} ===\n${content.trim()}`;
    });

    // Copy to clipboard instead of prompt (prompt truncates long text)
    const output = messages.join('\n\n');
    navigator.clipboard.writeText(output).then(() => {
        alert(`Copied ${messages.length} messages to clipboard!`);
    }).catch(() => {
        // Fallback to prompt if clipboard fails
        prompt('Copy messages:', output);
    });
})();
```

---

## Legacy Version (v1 - Plain Text)

Original version that uses `innerText` - does not preserve formatting. Kept for reference.

### Minified

```javascript
javascript:(function(){const%20messages=Array.from(document.querySelectorAll('[data-test-render-count]')).map((msg,i)=>{const%20isUser=msg.querySelector('[data-message-author-role="user"]')!==null;const%20isAssistant=msg.querySelector('[data-message-author-role="assistant"]')!==null;return`===%20MESSAGE%20${i}%20|%20${isUser?'USER':(isAssistant?'ASSISTANT':'UNKNOWN')}%20===\n${msg.innerText}`;});prompt('Copy%20messages:',messages.join('\n\n'));})();
```

### Full Version

```javascript
(function() {
    const messages = Array.from(document.querySelectorAll('[data-test-render-count]')).map((msg, i) => {
        const isUser = msg.querySelector('[data-message-author-role="user"]') !== null;
        const isAssistant = msg.querySelector('[data-message-author-role="assistant"]') !== null;
        return `=== MESSAGE ${i} | ${isUser ? 'USER' : (isAssistant ? 'ASSISTANT' : 'UNKNOWN')} ===\n${msg.innerText}`;
    });
    prompt('Copy messages:', messages.join('\n\n'));
})();
```

---

## Output Format

Both versions produce output in this format:

```
=== MESSAGE 0 | USER ===
User's first message...

=== MESSAGE 1 | ASSISTANT ===
Assistant's response...

=== MESSAGE 2 | USER ===
User's follow-up...
```

This format is parsed by `process-intake.py` which:
1. Splits on `=== MESSAGE N | ROLE ===` delimiters
2. Cleans UI artifacts (timestamps, "Show more", etc.)
3. Infers roles for any UNKNOWN messages
4. Outputs summary, transcript, and full versions

---

## Troubleshooting

**Clipboard access denied**: Some browsers block clipboard access. The v2 bookmarklet falls back to `prompt()` if clipboard fails.

**Missing messages**: The selector `[data-test-render-count]` targets Claude's message containers. If Claude updates their DOM structure, the selector may need updating.

**UNKNOWN roles**: Role detection looks for `[data-message-author-role="user"]` and `[data-message-author-role="assistant"]` attributes. If these aren't found, the message is marked UNKNOWN and `process-intake.py` will infer the role from conversation patterns.
