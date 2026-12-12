import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./style.css";
import { initialiseNetwork, mainnetRequestUnavailable } from "./networks";
void initialiseNetwork(location.search).then(() => ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    {mainnetRequestUnavailable() ? <main className="page-heading">
      <h1>Mainnet isn't live yet.</h1>
      <p>Use Onyx Live or Demo while deployment is pending.</p>
      <a href="/borrow?instance=live&network=onyx">Open Onyx</a>
    </main> : <App />}
  </React.StrictMode>,
));
