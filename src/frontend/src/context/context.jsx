// src/context/context.jsx
import { createContext, useState, useEffect } from "react";

export const Context = createContext();

// 🔹 Generate & store a stable user_id in the browser
let storedUserId = localStorage.getItem("user_id");
if (!storedUserId) {
  storedUserId = "user-" + crypto.randomUUID();
  localStorage.setItem("user_id", storedUserId);
}
const USER_ID = storedUserId;

const ContextProvider = (props) => {
  const [input, setInput] = useState("");
  const [recentPrompt, setrecentPrompt] = useState("");
  const [prevPrompts, setprevPrompts] = useState([]);
  const [showResult, setshowResult] = useState(false);
  const [loading, setLoading] = useState(false);
  const [resultData, setResultData] = useState("");
  const [games, setGames] = useState([]); // for cards / data if you ever need it

  // 🔹 Keep the full history objects from backend so we can reopen old chats
  const [historyItems, setHistoryItems] = useState([]);

  useEffect(() => {
    const loadHistory = async () => {
      try {
        const res = await fetch(`http://127.0.0.1:8000/api/history/${USER_ID}`);
        const data = await res.json();

        const history = data.history || [];
        setHistoryItems(history);

        // extract just the past user messages for sidebar labels
        const prompts = history
          .map(
            (h) =>
              h.user_message || h.userMessage || h.message || "" // be flexible with keys
          )
          .filter(Boolean);

        setprevPrompts(prompts);
      } catch (err) {
        console.error("Failed to load history", err);
      }
    };

    loadHistory();
  }, []);

  const delayPara = (index, nextWord) => {
    setTimeout(function () {
      setResultData((prev) => prev + nextWord);
    }, 75 * index);
  };

  const newChat = () => {
    setLoading(false);
    setshowResult(false);
    setResultData("");
    setGames([]);
    setInput("");
    setrecentPrompt("");
  };

  const handleKeyPress = (e) => {
    if (e.key === "Enter") {
      onSent();
    }
  };

  // 🔹 main send function – hits your FastAPI /api/chat
  const onSent = async () => {
    if (!input.trim()) return;

    setResultData("");
    setLoading(true);
    setshowResult(true);
    setrecentPrompt(input);
    setprevPrompts((prev) => [...prev, input]);

    try {
      const res = await fetch("http://127.0.0.1:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: input,
          user_id: USER_ID,
        }),
      });

      const data = await res.json();
      const reply = data.reply || "No reply from agent.";

      // keep your typing effect
      const responseArray = reply.split(" ");
      for (let i = 0; i < responseArray.length; i++) {
        const nextWord = responseArray[i];
        delayPara(i, nextWord + " ");
      }

      // optionally show games under the text if backend returns them
      if (data.games && data.games.length > 0) {
        const gamesHtml =
          "<br/><br/><strong>Recommended games:</strong><ul>" +
          data.games
            .map(
              (g) =>
                `<li><strong>${g.title}</strong>${
                  g.reason ? ` – ${g.reason}` : ""
                }</li>`
            )
            .join("") +
          "</ul>";

        setTimeout(() => {
          setResultData((prev) => prev + gamesHtml);
        }, 75 * responseArray.length + 200);
      }

      // 🔹 Optionally refresh history list after a successful chat
      // so sidebar shows the latest prompt too.
      try {
        const historyRes = await fetch(
          `http://127.0.0.1:8000/api/history/${USER_ID}`
        );
        const historyData = await historyRes.json();
        const history = historyData.history || [];
        setHistoryItems(history);
        const prompts = history
          .map(
            (h) =>
              h.user_message || h.userMessage || h.message || ""
          )
          .filter(Boolean);
        setprevPrompts(prompts);
      } catch (err) {
        console.error("Failed to refresh history", err);
      }
    } catch (err) {
      console.error(err);
      setResultData("Error contacting recommendation service.");
    } finally {
      setLoading(false);
      setInput("");
    }
  };

  // 🔹 Load a previous conversation from history when clicking in sidebar
  const loadConversation = (index) => {
    const item = historyItems[index];
    if (!item) return;

    const userMsg =
      item.user_message || item.userMessage || item.message || "";
    const reply = item.reply || "";

    setshowResult(true);
    setLoading(false);
    setrecentPrompt(userMsg);
    setInput("");

    // build the same style of resultData you use in onSent (but no typing effect)
    let full = reply;

    const itemGames = item.games || [];
    setGames(itemGames);

    if (itemGames.length > 0) {
      const gamesHtml =
        "<br/><br/><strong>Recommended games:</strong><ul>" +
        itemGames
          .map(
            (g) =>
              `<li><strong>${g.title}</strong>${
                g.reason ? ` – ${g.reason}` : ""
              }</li>`
          )
          .join("") +
        "</ul>";
      full += gamesHtml;
    }

    setResultData(full);
  };

  const contextValue = {
    showResult,
    setprevPrompts,
    onSent,
    recentPrompt,
    loading,
    resultData,
    input,
    setInput,
    prevPrompts,
    newChat,
    handleKeyPress,
    games,
    loadConversation, // ✅ exposed for Sidebar
  };

  return (
    <Context.Provider value={contextValue}>
      {props.children}
    </Context.Provider>
  );
};

export default ContextProvider;
