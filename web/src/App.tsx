import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowDownUp,
  BookOpen,
  ChartNoAxesCombined,
  CircleHelp,
  Leaf,
  Menu,
  RefreshCw,
  ShieldCheck,
  Wallet,
  X,
} from "lucide-react";
import { realmLink, type Instance } from "./config";
import {
  confirmTransaction,
  errorText,
  hashHex,
  transactionLink,
  waitForNextBlock,
} from "./chain";
import { attempt, fmt } from "./math";
import { Message, Outside } from "./components";
import { Borrow, Earn, Redeem, System, type PageProps } from "./pages";
import {
  connect,
  forgetConnection,
  restoreConnection,
  transact,
  type Action,
} from "./wallet";
import { clearDraft, initialInstance, instanceKey, store } from "./persistence";
import { useChain } from "./useChain";
import { WalletButton } from "./WalletButton";
import { ChainNotice, chainStatus } from "./ChainNotice";
import { StartHere } from "./StartHere";
const pages = ["borrow", "earn", "redeem", "system"] as const;
type Page = (typeof pages)[number];
const details = {
  borrow: { name: "Borrow", icon: Wallet },
  earn: { name: "Earn", icon: Leaf },
  redeem: { name: "Redeem", icon: ArrowDownUp },
  system: { name: "System", icon: ChartNoAxesCombined },
};
function initialPage(): Page {
  const name = location.pathname.slice(1);
  return pages.includes(name as Page) ? (name as Page) : "borrow";
}
export default function App() {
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
  const [tx, setTx] = useState<{
    hash: string | null;
    status: string;
    instance: Instance;
    error: boolean;
  } | null>(null);
  const state = useChain(instance, address, revision);
  useEffect(() => {
    const path = "/" + page + "?instance=" + instance;
    store(instanceKey, instance);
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
      if (!address || busy) return;
      const selected = instance;
      const formPage = page;
      setBusy(true);
      setWalletError(null);
      setTx({
        hash: null,
        status: "Review " + fn + " in Adena.",
        instance: selected,
        error: false,
      });
      try {
        const result = await transact(selected, address, fn, args, send);
        if (result.hash)
          setTx({
            hash: result.hash,
            status: result.error ?? "Submitted. Checking inclusion on Onyx…",
            instance: selected,
            error: !!result.error,
          });
        if (result.error) throw Error(result.error);
        if (!result.hash)
          throw Error(
            "Adena returned no transaction hash. Check wallet history before retrying.",
          );
        hashHex(result.hash);
        let confirmedHeight: string | null = null,
          lastError = "";
        for (let attempt = 0; attempt < 12; attempt++) {
          try {
            const height = await confirmTransaction(result.hash);
            confirmedHeight = height;
            break;
          } catch (e) {
            lastError = errorText(e);
            if (lastError.includes("reverted")) throw e;
            await new Promise((r) => setTimeout(r, 2000));
          }
        }
        if (confirmedHeight) {
          clearDraft(formPage, selected);
          const form = selected + ":" + formPage;
          setFormVersions((previous) => ({
            ...previous,
            [form]: (previous[form] ?? 0) + 1,
          }));
          setTx({
            hash: result.hash,
            status:
              "Confirmed at block " +
              confirmedHeight +
              ". Waiting for the next block to refresh balances…",
            instance: selected,
            error: false,
          });
          try {
            await waitForNextBlock(confirmedHeight);
            setTx({
              hash: result.hash,
              status:
                "Confirmed at block " +
                confirmedHeight +
                ". Automatic balance refresh requested.",
              instance: selected,
              error: false,
            });
          } catch (error) {
            setTx({
              hash: result.hash,
              status:
                "Confirmed at block " +
                confirmedHeight +
                ". " +
                errorText(error),
              instance: selected,
              error: false,
            });
          }
        } else
          setTx({
            hash: result.hash,
            status:
              "Confirmation is unavailable: " +
              lastError +
              ". Check this hash before retrying.",
            instance: selected,
            error: true,
          });
      } catch (e) {
        setTx((previous) => ({
          hash: previous?.hash ?? null,
          status: errorText(e),
          instance: selected,
          error: true,
        }));
      } finally {
        setRevision((v) => v + 1);
        setBusy(false);
      }
    },
    [address, busy, instance, page],
  );
  const changePage = (p: Page) => {
    if (p !== page)
      history.pushState(null, "", "/" + p + "?instance=" + instance);
    setPage(p);
    setMenu(false);
  };
  const props: PageProps = {
    state,
    address,
    instance,
    busy,
    submit,
    connect: doConnect,
    changeInstance: setInstance,
  };
  const s = state.oracle.data;
  const health = chainStatus(state.oracle);
  const formKey = instance + ":" + (formVersions[instance + ":" + page] ?? 0);
  const txLink = tx?.hash ? attempt(() => transactionLink(tx.hash!)) : null;
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <aside className={"sidebar " + (menu ? "mobile-open" : "")}>
        <a
          className="brand"
          href="/borrow"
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
                href={"/" + p + "?instance=" + instance}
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
          <span className="testnet-label">ONYX TESTNET · UNAUDITED</span>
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
            <div className="segmented instance-switch" aria-label="Instance">
              <button
                aria-pressed={instance === "live"}
                disabled={busy}
                onClick={() => setInstance("live")}
              >
                Live
              </button>
              <button
                aria-pressed={instance === "demo"}
                disabled={busy}
                onClick={() => setInstance("demo")}
              >
                Demo
              </button>
            </div>
            <span className="network-label">
              <i />
              Onyx testnet
            </span>
            <WalletButton
              key={address}
              address={address}
              busy={busy}
              account={state.account}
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
              {instance === "demo" ? "DemoFeed" : "Clarion"}{" "}
              {health === "loading"
                ? "· reading chain…"
                : health === "unreachable"
                  ? "· connection unavailable"
                  : s?.available
                    ? "· price available"
                    : "· price unavailable"}
            </span>
            <button
              className="text-button refresh"
              disabled={state.loading || busy}
              onClick={() => setRevision((v) => v + 1)}
            >
              <RefreshCw size={14} className={state.loading ? "spin" : ""} />
              Refresh
            </button>
          </div>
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
            retry={() => setRevision((value) => value + 1)}
          />
          {walletError && <Message error>{walletError}</Message>}
          <StartHere instance={instance} />
          {tx && (
            <div
              className={"transaction " + (tx.error ? "error" : "")}
              role="status"
            >
              <strong>
                {tx.instance === "demo" ? "DEMO" : "Live"} transaction
              </strong>
              <p>{tx.status}</p>
              {tx.hash && (
                <>
                  <code>{tx.hash}</code>
                  {txLink ? (
                    <Outside href={txLink}>View transaction</Outside>
                  ) : (
                    <span>
                      Explorer link unavailable: unrecognised hash format.
                    </span>
                  )}
                </>
              )}
            </div>
          )}
          {page === "borrow" ? (
            <Borrow key={formKey} {...props} />
          ) : page === "earn" ? (
            <Earn key={formKey} {...props} />
          ) : page === "redeem" ? (
            <Redeem key={formKey} {...props} />
          ) : (
            <System key={instance} {...props} />
          )}
          <footer>
            <span>
              <span className="footer-mark">i.</span> A little more certainty. A
              little more possibility.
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
                {s?.available ? "GNOT $" + fmt(s.price, 8, 8) : "Price —"} ·
                Testnet only. Unaudited.
              </small>
            </span>
          </footer>
        </main>
      </div>
    </div>
  );
}
