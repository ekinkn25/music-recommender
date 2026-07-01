// src/App.jsx
import { useState, useEffect, useRef } from "react";
import "./App.css";
import CassetteLoader from "./CassetteLoader";

const API_URL = "http://localhost:8000";
const MIN_LOADING_MS = 5000;

export default function App() {
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [selected, setSelected] = useState(null);
  const [base, setBase] = useState(null);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const boxRef = useRef(null);

  // hangi ekran: idle | loading | results
  const phase = loading ? "loading" : (results.length > 0 ? "results" : "idle");

  useEffect(() => {
    if (selected) return;
    if (query.trim().length < 2) { setSuggestions([]); return; }
    const t = setTimeout(async () => {
      try {
        const res = await fetch(`${API_URL}/search?q=${encodeURIComponent(query)}`);
        if (res.ok) setSuggestions(await res.json());
      } catch { /* sessiz gec */ }
    }, 300);
    return () => clearTimeout(t);
  }, [query, selected]);

  useEffect(() => {
    const onClick = (e) => {
      if (boxRef.current && !boxRef.current.contains(e.target)) setSuggestions([]);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  const pick = (s) => {
    setSelected(s);
    setQuery(`${s.track_name} — ${s.artist}`);
    setSuggestions([]);
  };

  const generate = async () => {
    if (!selected) { setError("Once listeden bir sarki sec."); return; }
    setLoading(true);
    setError("");
    setResults([]);
    setBase(null);
    try {
      const fetchData = (async () => {
        const url =
          `${API_URL}/recommend?song=${encodeURIComponent(selected.track_name)}` +
          `&artist=${encodeURIComponent(selected.artist)}`;
        const res = await fetch(url);
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          throw new Error(data.detail || "Sarki bulunamadi.");
        }
        return res.json();
      })();
      const minWait = new Promise((resolve) => setTimeout(resolve, MIN_LOADING_MS));
      const [data] = await Promise.all([fetchData, minWait]);
      setBase(data.base);
      setResults(data.recommendations);
    } catch (e) {
      setError(e.message || "Bir hata olustu. Backend calisiyor mu?");
    } finally {
      setLoading(false);
    }
  };

  const restart = () => window.location.reload();

  // backend match gonderdiyse onu kullan; yoksa siraya gore tahmin et
  const matchPct = (item, i) =>
    typeof item.match === "number" ? item.match : Math.max(60, 99 - i * 2);

  return (
    <div className="page">
      <div className="container">
        <h1 className="heading">🎵 Sarki Onerici</h1>
        <p className="subtitle">
          Sarki adini yaz, listeden dogru olani sec, sonra Generate'e bas.
        </p>

        {phase === "idle" && (
          <div className="idleRow">
            <div className="cassetteSlot">
              <CassetteLoader spinning={false} size={350} />
            </div>
            <div className="controls">
              <div className="searchBox" ref={boxRef}>
                <input
                  className="input"
                  placeholder="Sarki adi yaz..."
                  value={query}
                  onChange={(e) => { setQuery(e.target.value); setSelected(null); }}
                />
                {suggestions.length > 0 && (
                  <ul className="suggestions">
                    {suggestions.map((s, i) => (
                      <li key={`${s.track_name}-${i}`} className="suggestionItem"
                          onClick={() => pick(s)}>
                        <span className="sTitle">{s.track_name}</span>
                        <span className="sArtist">{s.artist}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <button className="button" onClick={generate}>Generate</button>
              {error && <p className="error">{error}</p>}
            </div>
          </div>
        )}

        {phase === "loading" && (
          <div className="loaderCenter">
            <CassetteLoader spinning={true} size={800} />
            <div className="loaderText">
              Loading
              <span className="cdot">.</span>
              <span className="cdot">.</span>
              <span className="cdot">.</span>
            </div>
          </div>
        )}

        {phase === "results" && (
          <div className="results">
            {base && (
              <div className="card base">
                <span className="rank">♪</span>
                <div className="cardBody">
                  <span className="cardTitle">{base.name}</span>
                  <span className="cardArtist">{base.artists}</span>
                </div>
                <span className="baseTag">sectigin</span>
              </div>
            )}

            <ul className="list">
              {results.map((item, i) => (
                <li className="card" key={`${item.name}-${i}`}>
                  <span className="rank">{i + 1}</span>
                  <div className="cardBody">
                    <span className="cardTitle">{item.name}</span>
                    <span className="cardArtist">{item.artists}</span>
                    {item.genre && <span className="genre">{item.genre}</span>}
                  </div>
                  <span className="matchPill">%{matchPct(item, i)}</span>
                </li>
              ))}
            </ul>

            <button className="restart" onClick={restart}>Yeniden Basla</button>
          </div>
        )}
      </div>
    </div>
  );
}