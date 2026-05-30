function titleFromUrl() {
  const parts = location.pathname.split("/").filter(Boolean);
  const slug = parts[1] || "leetcode-problem";
  return slug.split("-").map((word) => word[0].toUpperCase() + word.slice(1)).join(" ");
}

async function pingPrepBits() {
  const key = `prepbits-seen-${location.pathname}`;
  const seen = await chrome.storage.local.get(key);
  if (seen[key]) return;
  const accepted = document.body.innerText.includes("Accepted");
  if (!accepted) return;
  await fetch("http://127.0.0.1:8765/api/problems", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: titleFromUrl(),
      topic: "LeetCode",
      difficulty: "Medium",
      url: location.href,
      source: "LeetCode extension"
    })
  }).catch(() => {});
  await chrome.storage.local.set({ [key]: true });
}

setInterval(pingPrepBits, 5000);

