"""Unicode characters and file names; artwork is bundled locally."""
TEMPLATE_EMOJIS = [
    "📱", "💻", "⌚", "🎧", "🔋", "📦", "💰", "💵", "💳", "💸",
    "🏷️", "🛍️", "🔄", "✨", "🔥", "🎁", "🚀", "⭐", "✅", "❌",
    "⚠️", "❗", "📌", "🔔", "😊", "😍", "👍", "🤝", "💛", "📍",
]


def emoji_key(emoji):
    return "-".join(f"{ord(char):x}" for char in emoji if ord(char) != 0xFE0F)
