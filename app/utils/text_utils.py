import re

def normalize_channel_name(channel_input: str) -> str:
    """
    Kanal nomini standart @username formatiga o'tkazadi.
    https://t.me/python_uz -> @python_uz
    """
    channel_input = channel_input.strip()
    if channel_input.startswith("https://t.me/"):
        channel_input = "@" + channel_input.replace("https://t.me/", "")
    elif channel_input.startswith("t.me/"):
        channel_input = "@" + channel_input.replace("t.me/", "")
    elif not channel_input.startswith("@") and not (channel_input.startswith("-100") and channel_input[1:].isdigit()):
        channel_input = "@" + channel_input
    
    channel_input = channel_input.split('?')[0].strip('/')
    return channel_input.lower()

def split_markdown_message(text: str, max_length: int = 3800) -> list[str]:
    """
    Xabarni uzunligi bo'yicha qismlarga bo'ladi.
    Agar qirqilgan joyda Markdown belgisi (masalan, '*') ochiq qolgan bo'lsa,
    uni joriy qismda yopib, keyingi qism boshida qayta ochadi.
    """
    chunks = []
    current_chunk = ""
    
    # Telegram Markdown da asosan * (qalin) va _ (qiya) ishlatiladi.
    # Biz ularning ochiq/yopiq holatini sanaymiz.
    open_bold = False
    open_italic = False
    
    # Textni so'zlarga bo'lamiz
    words = text.split(' ')
    
    for i, word in enumerate(words):
        # Check formatting in the word
        # This is a simple counter. It doesn't cover all edge cases but works for standard AI outputs.
        bold_count = word.count('*')
        italic_count = word.count('_')
        
        if bold_count % 2 != 0:
            open_bold = not open_bold
        if italic_count % 2 != 0:
            open_italic = not open_italic
            
        word_str = word + (' ' if i < len(words) - 1 else '')
        
        if len(current_chunk) + len(word_str) > max_length:
            if not current_chunk:
                # Bitta so'z o'zi max_length dan katta (juda kam uchraydi)
                current_chunk = word_str
                continue
                
            # Ochiq qolgan teglarni yopamiz
            closing_tags = ""
            if open_italic: closing_tags += "_"
            if open_bold: closing_tags += "*"
            
            chunks.append(current_chunk.strip() + closing_tags)
            
            # Keyingi qismni ochilishi kerak bo'lgan teglar bilan boshlaymiz
            opening_tags = ""
            if open_bold: opening_tags += "*"
            if open_italic: opening_tags += "_"
            
            current_chunk = opening_tags + word_str
        else:
            current_chunk += word_str

    if current_chunk:
        # Oxirgi qismda ochiq qolgan bo'lsa, yopamiz
        closing_tags = ""
        if open_italic: closing_tags += "_"
        if open_bold: closing_tags += "*"
        chunks.append(current_chunk.strip() + closing_tags)

    return chunks

def split_html_message(html_text: str, max_length: int = 3800) -> list[str]:
    # Eski HTML funksiyasini qayta tiklaymiz, chunki bot_service da ishlatiladi
    chunks = []
    current_chunk = []
    current_length = 0
    open_tags = []
    
    tag_regex = re.compile(r'(<[^>]+>)')
    tokens = tag_regex.split(html_text)
    
    for token in tokens:
        if not token: continue
        
        if tag_regex.match(token):
            is_closing = token.startswith('</')
            tag_name_match = re.match(r'</?([a-zA-Z0-9]+)', token)
            if tag_name_match:
                tag_name = tag_name_match.group(1)
                if is_closing:
                    for i in reversed(range(len(open_tags))):
                        if open_tags[i][0] == tag_name:
                            open_tags.pop(i)
                            break
                else:
                    open_tags.append((tag_name, token))
            current_chunk.append(token)
            current_length += len(token)
        else:
            words = token.split(' ')
            for i, word in enumerate(words):
                word_str = word + (' ' if i < len(words) - 1 else '')
                if current_length + len(word_str) > max_length:
                    if not current_chunk:
                         current_chunk.append(word_str)
                         current_length += len(word_str)
                         continue
                    closing_str = ''.join([f'</{tag[0]}>' for tag in reversed(open_tags)])
                    chunks.append(''.join(current_chunk) + closing_str)
                    opening_str = ''.join([tag[1] for tag in open_tags])
                    current_chunk = [opening_str, word_str]
                    current_length = len(opening_str) + len(word_str)
                else:
                    current_chunk.append(word_str)
                    current_length += len(word_str)
    if current_chunk:
        chunks.append(''.join(current_chunk))
    return chunks
