import { Component } from "react";
import { t } from "../i18n.js";

/* Filet de sécurité : en cas d'erreur, on affiche un message et le détail, au lieu d'une page blanche. */
export default class ErrorBoundary extends Component {
  constructor(props) { super(props); this.state = { error: null }; }
  static getDerivedStateFromError(error) { return { error }; }
  componentDidCatch(error, info) { console.error("Erreur du site :", error, info); }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="card" style={{ maxWidth: 560, margin: "40px auto", textAlign: "center" }}>
        <h2>{t("err_title")}</h2>
        <p className="muted small" style={{ wordBreak: "break-word" }}>{String(this.state.error?.message || this.state.error)}</p>
        <button className="btn" onClick={() => window.location.reload()}>{t("err_retry")}</button>
      </div>
    );
  }
}
