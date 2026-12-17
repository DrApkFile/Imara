import { discoverMainnet } from "./networks";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowDownUp,
  BookOpen,
  BookText,
  ChartNoAxesCombined,
  CircleHelp,
  Leaf,
  Menu,
  RefreshCw,
  ShieldCheck,
  Wallet,
  X,
} from "lucide-react";
import { config, realmLink, type Instance } from "./config";
import { instanceHelp } from "./instanceLabel";
import {
  confirmTransaction,
  errorText,
  waitForNextBlock,
} from "./chain";
import { fmt } from "./math";
import { Message, Outside } from "./components";
import { Borrow, Earn, Redeem, System, Usage, type PageProps } from "./pages";
import {
  connect,
  forgetConnection,
  restoreConnection,
  transact,
  type Action,
} from "./wallet";
import { clearDraft, initialInstance, instanceKey, store } from "./persistence";
import { useChain } from "./useChain";
import { MarketStrip } from "./MarketStrip";
import { freshForAction, snapshotFields } from "./snapshotCache";
import { WalletButton } from "./WalletButton";
import { ChainNotice, chainStatus } from "./ChainNotice";
import { StartHere } from "./StartHere";
import { actionAmount, recentActivity, rememberActivity, type Activity } from "./activity";
import { RecentActivity, TransactionReceipt } from "./TransactionReceipt";
const pages = ["borrow", "earn", "redeem", "system", "usage"] as const;
type Page = (typeof pages)[number];
const details = {
  borrow: { name: "Borrow", icon: Wallet },
  earn: { name: "Earn", icon: Leaf },
  redeem: { name: "Redeem", icon: ArrowDownUp },
  system: { name: "System", icon: ChartNoAxesCombined },
  usage: { name: "Usage", icon: ChartNoAxesCombined },
};
function initialPage(): Page {
  const name = location.pathname.slice(1);
  return pages.includes(name as Page) ? (name as Page) : "borrow";
}
export default function App() {
  const [mainnetAvailable, setMainnetAvailable] = useState(false);
  useEffect(() => { let active = true; void discoverMainnet().then(value => { if (active) setMainnetAvailable(value); }); return () => { active = false; }; }, []);
  const [page, setPage] = useState<Page>(initialPage);
  const [instance, setInstance] = useState<Instance>(() =>
    initialInstance(location.search),
  );
  const walletEpoch = useRef(0);
  const [formVersions, setFormVersions] = useState<Record<string, number>>({});
  const [address, setAddress] = useState<string | null>(null),
    [revision, setRevision] = useState(0),
    [busy, setBusy] = useState(false),
    [menu, setMenu] = useState(false);
  const [walletError, setWalletError] = useState<string | null>(null);
  const [tx, setTx] = useState<Activity | null>(null);
  const state = useChain(instance, address, revision);
  useEffect(() => {
    const path = "/" + page + "?instance=" + instance + (config.network === "mainnet" ? "&network=mainnet" : "");
    store(instanceKey + (config.network === "mainnet" ? ".gnoland-1" : ""), instance);
    history.replaceState(null, "", path + location.hash);
    document.title =
      details[page].name + " · Imara" + (instance === "demo" ? " DEMO" : "");
  }, [page, instance]);
  useEffect(() => {
    const restore = () => {
      setPage(initialPage());
      setInstance(initialInstance(location.search));
    };
    window.addEventListener("popstate", restore);
    return () => window.removeEventListener("popstate", restore);
  }, []);
  useEffect(() => {
    let cancelled = false;
    const epoch = walletEpoch.current;
    const current = () => !cancelled && walletEpoch.current === epoch;
    void restoreConnection(current).then((user) => {
      if (current() && user) setAddress(user.address);
    });
    return () => {
      cancelled = true;
    };
  }, []);
  useEffect(() => {
    if (busy || state.loading) return;
    const timer = setInterval(() => {
      setRevision((v) => v + 1);
    }, 60000);
    return () => clearInterval(timer);
  }, [busy, state.loading]);
  const doConnect = useCallback(async () => {
    walletEpoch.current++;
    setWalletError(null);
    setBusy(true);
    try {
      const user = await connect();
      setAddress(user.address);
    } catch (e) {
      setWalletError(errorText(e));
    } finally {
      setBusy(false);
    }
  }, []);
  const submit = useCallback(
    async (fn: Action, args: string[] = [], send = 0n) => {
      if (!address || busy || !freshForAction(state, fn)) return;
      const selected = instance, formPage = page;
      const account = state.account.data, params = state.params.data;
      const needed = account?.neededToClose ?? (account?.debt != null && params
        ? (account.debt > params.reserve ? account.debt - params.reserve : 0n) : null);
      const now = new Date().toISOString();
      let entry: Activity = {
        id: crypto.randomUUID(), address, instance: selected, action: fn,
        amount: actionAmount(fn, args, send, account ? { ...account, neededToClose: needed } : undefined),
        hash: null, height: null, state: "review", message: "Review " + fn + " in Adena.",
        at: now, updatedAt: now,
      };
      const update = (patch: Partial<Activity>) => {
        entry = { ...entry, ...patch, updatedAt: new Date().toISOString() };
        rememberActivity(entry);
        setTx(entry);
      };
      setBusy(true); setWalletError(null); update({});
      try {
        const result = await transact(selected, address, fn, args, send);
        if (result.hash) update({ hash: result.hash, state: "submitted",
          message: result.error ?? "Submitted. Checking inclusion on " + config.label + "…" });
        if (result.error) throw Error(result.error);
        if (!result.hash) throw Error("Adena returned no transaction hash. Check wallet history before retrying.");
        let confirmedHeight: string | null = null, lastError = "";
        for (let attempt = 0; attempt < 12; attempt++) {
          try { confirmedHeight = await confirmTransaction(result.hash); break; }
          catch (error) {
            lastError = errorText(error);
            if (lastError.includes("reverted")) throw error;
            await new Promise((resolve) => setTimeout(resolve, 2000));
          }
        }
        if (confirmedHeight) {
          clearDraft(formPage, selected);
          const form = selected + ":" + formPage;
          setFormVersions((previous) => ({ ...previous, [form]: (previous[form] ?? 0) + 1 }));
          update({ state: "confirmed", height: confirmedHeight,
            message: "Confirmed at block " + confirmedHeight + ". Waiting for the next block to refresh balances…" });
          try {
            await waitForNextBlock(confirmedHeight);
            update({ message: "Confirmed at block " + confirmedHeight + ". Automatic balance refresh requested." });
          } catch (error) { update({ message: "Confirmed at block " + confirmedHeight + ". " + errorText(error) }); }
        } else update({ state: "unconfirmed", message: "Confirmation is unavailable: " + lastError + ". Check this hash before retrying." });
      } catch (error) { update({ state: "failed", message: errorText(error) }); }
      finally { setRevision((value) => value + 1); setBusy(false); }
    }, [address, busy, instance, page, state],
  );
  const changePage = (p: Page) => {
    if (p !== page)
      history.pushState(null, "", "/" + p + "?instance=" + instance + (config.network === "mainnet" ? "&network=mainnet" : ""));
    setPage(p);
    setMenu(false);
  };
  const props: PageProps = {
    state: { ...state.display, loading: state.loading && state.reused.length === 0 },
    address,
    instance,
    busy,
    canSubmit: action => freshForAction(state, action),
    submit,
    connect: doConnect,
    changeInstance: setInstance,
  };
  const s = state.oracle.data;
  const displayedPrice = state.display.oracle.data;
  const health = chainStatus(state.oracle);
  const formKey = instance + ":" + (formVersions[instance + ":" + page] ?? 0);
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <aside className={"sidebar " + (menu ? "mobile-open" : "")}>
        <a
          className="brand"
          href={"/borrow?instance=" + instance + (config.network === "mainnet" ? "&network=mainnet" : "")}
          onClick={(e) => {
            e.preventDefault();
            changePage("borrow");
          }}
          aria-label="Imara home"
        >
          <span className="brand-mark">
            <i />
            <i />
            <i />
          </span>
          <span>
            imara<span className="brand-period">.</span>
          </span>
        </a>
        <span className="brand-subtitle">A STEADIER PLACE</span>
        <nav aria-label="Main navigation">
          {pages.map((p) => {
            const Icon = details[p].icon;
            return (
              <a
                key={p}
                href={"/" + p + "?instance=" + instance + (config.network === "mainnet" ? "&network=mainnet" : "")}
                onClick={(e) => {
                  e.preventDefault();
                  changePage(p);
                }}
                aria-current={page === p ? "page" : undefined}
              >
                <Icon size={20} />
                {details[p].name}
                {page === p && <i />}
              </a>
            );
          })}
          <a href="/docs/">
            <BookText size={20} />
            Docs
          </a>
        </nav>
        <div className="sidebar-bottom">
          <div className="immutable">
            <ShieldCheck size={22} />
            <h3>Built to hold steady.</h3>
            <p>
              Open source. Immutable rules.
              <br />
              Always yours to explore.
            </p>
          </div>
          <Outside href={realmLink(instance)}>
            <BookOpen size={16} />
            View on-chain
          </Outside>
          <Outside href="https://github.com/DrApkFile/Imara">
            <CircleHelp size={16} />
            About Imara
          </Outside>
          <span className="testnet-label">{config.network === "mainnet" ? "MAINNET · UNAUDITED" : "ONYX TESTNET · UNAUDITED"}</span>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <button
            className="menu-button"
            aria-label={menu ? "Close navigation" : "Open navigation"}
            onClick={() => setMenu((v) => !v)}
          >
            {menu ? <X /> : <Menu />}
          </button>
          <div className="breadcrumb">
            <strong>{details[page].name}</strong>
          </div>
          <div className="topbar-actions">
            <div className="segmented instance-switch" aria-label="Network">
              {config.network === "onyx" && <button
                aria-pressed={instance === "demo"}
                disabled={busy}
                title={instanceHelp.Demo}
                onClick={() => setInstance("demo")}
              >
                Demo
              </button>}
              <button
                aria-pressed={config.network === "onyx" && instance === "live"}
                disabled={busy}
                title={instanceHelp.Testnet}
                onClick={() => { if (config.network === "mainnet") location.href = "/" + page + "?instance=live&network=onyx"; else setInstance("live"); }}
              >
                Testnet
              </button>
              {mainnetAvailable && <button disabled={busy} aria-pressed={config.network === "mainnet"} title={instanceHelp.Mainnet} onClick={() => { location.href = "/" + page + "?instance=live&network=" + "mainnet"; }}>Mainnet</button>}
            </div>
            <span className="network-label">
              <i />
              {config.label}
            </span>
            <WalletButton
              key={address}
              address={address}
              busy={busy}
              account={state.display.account}
              connect={doConnect}
              disconnect={() => {
                walletEpoch.current++;
                forgetConnection();
                setAddress(null);
                setWalletError(null);
              }}
            />
          </div>
        </header>
        <main id="main" tabIndex={-1}>
          <div className="workspace-meta">
            <span>
              <i
                className={"health-dot " + (s?.available ? "available" : "")}
              />
              {instance === "demo" ? "DemoFeed" : config.network === "mainnet" ? "Imara oracle" : "Clarion"}{" "}
              {health === "loading" || health === "unreachable"
                ? state.cached.oracle.data ? "· refreshing" : "· reading chain…"
                  : s?.available
                    ? "· price available"
                    : "· price unavailable"}
            </span>
            <button
              className="text-button refresh"
              disabled={busy}
              onClick={() => setRevision((v) => v + 1)}
            >
              <RefreshCw size={14} className={state.loading ? "spin" : ""} />
              Refresh
            </button>
          </div>
          {state.usedBackup && <p className="fine-print rpc-source">Onyx fallback used: ITRocket RPC.</p>}
          {instance === "demo" && (
            <div className="demo-banner">
              <strong>DEMO</strong>
              <span>
                Separate test instance · Deployer-set price · These prices are
                for demonstrations.
              </span>
            </div>
          )}
          <ChainNotice
            freshness={state.freshness}
            sourceLabel={instance === "demo" ? "DemoFeed" : "GNOT/USD"}
            system={state.oracle}
            cached={state.cached?.oracle.data}
            refreshing={state.loading || state.reused.length > 0}
            updatedAt={state.updatedAt}
            details={snapshotFields.flatMap(field => state[field].error ? [field + ": " + state[field].error] : [])
              .concat(Object.entries(state.account.data?.errors ?? {}).map(([field, error]) => field + ": " + error))}
            retry={() => setRevision((value) => value + 1)}
          />
          {walletError && <Message error>{walletError}</Message>}
          <StartHere instance={instance} />
          <MarketStrip key={config.chainId + ":" + instance} instance={instance} revision={revision} oracle={state.oracle} />
          {tx && tx.address === address && <TransactionReceipt key={tx.id + ":" + tx.hash} entry={tx} />}
          {page === "borrow" ? (
            <Borrow key={formKey} {...props} />
          ) : page === "earn" ? (
            <Earn key={formKey} {...props} />
          ) : page === "redeem" ? (
            <Redeem key={formKey} {...props} />
          ) : page === "system" ? (
            <System key={instance} {...props} />
          ) : (
            <Usage key={"usage:" + config.chainId + ":" + instance} {...props} />
          )}
          {address && <RecentActivity entries={recentActivity(address)} />}
          <footer>
            <span className="footer-about">
              <span className="footer-tagline"><span className="footer-mark">i.</span><span>A little more certainty. A little more possibility.</span></span>
              <Outside href="https://github.com/DrApkFile/Imara/blob/main/docs/DESIGN.md">Design choices and roadmap</Outside>
            </span>
            <span>
              {s?.height
                ? "Observed block " + s.height
                : state.cached?.oracle.data
                  ? "Last successful snapshot · block " +
                    state.cached.oracle.data.height
                  : "Awaiting chain data"}{" "}
              · {instance === "demo" ? "DEMO3" : "LIVE V2"}
              <br />
              <small>
                {displayedPrice?.available ? (s ? "GNOT $" : "Last GNOT $") + fmt(displayedPrice.price, 8, 8) : "Price —"} ·
                {config.network === "mainnet" ? "Mainnet. Unaudited." : "Testnet only. Unaudited."}
              </small>
            </span>
          </footer>
        </main>
      </div>
    </div>
  );
}
