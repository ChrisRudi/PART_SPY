def letters(word, at):
    return at >= 0 and len(word) >= at+2 and word[at:at+2].isalpha()


def pieces(text):
    """Wörter mit dem Leerzeichen davor. Nach einem Bindestrich zwischen Buchstaben darf auch getrennt werden"""
    for word in text.split(' '):
        gap, start = ' ', 0
        for i in range(2, len(word)-2):
            if word[i] == '-' and i-2 >= start and letters(word, i-2) and letters(word, i+1):
                yield gap, word[start:i+1]
                gap, start = '', i+1
        yield gap, word[start:]


def wrap(text, width):
    lines, line = [], ''
    for gap, word in pieces(text):
        while word:
            gap = gap if line else ''
            room = width-len(line)-len(gap)
            if len(word) <= room:
                line, word = line+gap+word, ''
            elif len(word) > width and room > 0:      # überlanges Wort teilen, wie in Python
                line, word = line+gap+word[:room], word[room:]
            else:
                lines.append(line)
                line = ''
    return lines+[line] if line else lines
