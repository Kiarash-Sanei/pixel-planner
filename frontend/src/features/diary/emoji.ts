/** The diary's emoji, by group. Separated by spaces, because one emoji can be several characters. */
export const EMOJI = Object.entries({
  Feelings: '😀 😄 😁 😂 🤣 😊 🙂 😉 😍 🥰 😘 😋 😎 🤩 🥳 😌 😴 🤔 🤨 😐 😬 🙄 😮 😳 🥺 😢 😭 😤 😠 😡 🤯 😱 😰 😞 😔 😩 🥱 🤒 🤕 🤗 🤭 🤫 🫠 🥲',
  'People and hearts': '👍 👎 👌 ✌️ 🤞 🤝 👏 🙌 🙏 💪 👋 🫶 👀 🧠 👶 👩 👨 👫 👨‍👩‍👧 ❤️ 🧡 💛 💚 💙 💜 🖤 🤍 💔 💕 💖 💯 💋 💌',
  'Food and drink': '☕ 🍵 🥤 🍺 🍷 🍞 🧀 🍳 🥗 🍕 🍔 🍟 🍝 🍚 🍲 🍣 🥙 🍎 🍌 🍉 🍇 🍓 🍫 🍰 🎂 🍦 🍪',
  'Activities': '🎉 🎁 🎈 🎵 🎧 🎸 🎬 🎮 🎲 🎨 📚 📖 ✍️ 💻 📱 📷 ⚽ 🏀 🏐 🎾 🏊 🏃 🚴 🧘 🏋️ 🏆 🛒 💼 🎓 🧹 💤',
  'Places and nature': '🏠 🏫 🏢 🏥 🏖️ 🏔️ 🏕️ ✈️ 🚗 🚌 🚇 🚲 🌍 ☀️ 🌤️ ☁️ 🌧️ ⛈️ ❄️ 🌈 🌙 ⭐ 🔥 🌊 🌸 🌹 🌻 🌳 🍂 🐶 🐱 🐦 🦋',
  Symbols: '✅ ❌ ❗ ❓ ⚠️ 💡 📌 📅 ⏰ ⏳ 💰 🔒 🔑 ➡️ ⬆️ ⬇️ 🔁 ✨ 🎯 🚀',
}).map(([name, list]) => ({ name, items: list.split(' ') }));
