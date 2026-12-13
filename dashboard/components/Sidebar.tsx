import Link from "next/link";

export type SidebarPage = "overview" | "provenance" | "code-candidates" | "verification" | "telemetry" | "ingest" | "rules" | "intel" | "sbom" | "manual" | "detail" | "live" | "demo-lab";
type SidebarState = "ready" | "loading" | "error";

export default function Sidebar({
  active,
  state = "ready",
  subtitle = "Read-only workspace"
}: {
  active: SidebarPage;
  state?: SidebarState;
  subtitle?: string;
}) {
  const dotClass = state === "error"
    ? "connection-dot disconnected"
    : state === "loading"
      ? "connection-dot checking"
      : "connection-dot";

  return (
    <aside className="sidebar">
      <Link href="/" className="brand">
        <span className="brand-mark"><i /><i /><i /></span>
        <span><strong>CHAIN2WIRE</strong><small>SECURITY OPERATIONS</small></span>
      </Link>
      <div className="side-label">WORKSPACE</div>
      <Link href="/" className={active === "overview" ? "nav-item active" : "nav-item"} aria-current={active === "overview" ? "page" : undefined}>
        <span className="nav-glyph">▦</span> Incident overview
      </Link>
      <div className="side-label">EXAMINER DEMO</div>
      <Link href="/demo-lab" className={active === "demo-lab" ? "nav-item active" : "nav-item"} aria-current={active === "demo-lab" ? "page" : undefined}>
        <span className="nav-glyph">⚑</span> Attack simulator
      </Link>
      <div className="side-label">LIVE OPERATIONS</div>
      <Link href="/live" className={active === "live" ? "nav-item active" : "nav-item"} aria-current={active === "live" ? "page" : undefined}>
        <span className="nav-glyph">◉</span> Live workspace
      </Link>
      <div className="side-label">OPERATIONS</div>
      <Link href="/manual" className={active === "manual" ? "nav-item active" : "nav-item"} aria-current={active === "manual" ? "page" : undefined}>
        <span className="nav-glyph">?</span> Operator manual
      </Link>
      <div className="side-label">DATA & ANALYSIS</div>
      <Link href="/provenance" className={active === "provenance" ? "nav-item active" : "nav-item"} aria-current={active === "provenance" ? "page" : undefined}>
        <span className="nav-glyph">⌘</span> Provenance graph
      </Link>
      <Link href="/code-candidates" className={active === "code-candidates" ? "nav-item active" : "nav-item"} aria-current={active === "code-candidates" ? "page" : undefined}>
        <span className="nav-glyph">⌑</span> Code candidates
      </Link>
      <Link href="/verification" className={active === "verification" ? "nav-item active" : "nav-item"} aria-current={active === "verification" ? "page" : undefined}>
        <span className="nav-glyph">◈</span> Verification lab
      </Link>
      <Link href="/ingest" className={active === "ingest" ? "nav-item active" : "nav-item"} aria-current={active === "ingest" ? "page" : undefined}>
        <span className="nav-glyph">⇧</span> Import telemetry
      </Link>
      <Link href="/telemetry" className={active === "telemetry" ? "nav-item active" : "nav-item"} aria-current={active === "telemetry" ? "page" : undefined}>
        <span className="nav-glyph">≋</span> Telemetry records
      </Link>
      <Link href="/rules" className={active === "rules" ? "nav-item active" : "nav-item"} aria-current={active === "rules" ? "page" : undefined}>
        <span className="nav-glyph">⌘</span> Detection rules
      </Link>
      <Link href="/threat-intel/kev" className={active === "intel" ? "nav-item active" : "nav-item"} aria-current={active === "intel" ? "page" : undefined}>
        <span className="nav-glyph">⌖</span> Threat intelligence
      </Link>
      <Link href="/sbom" className={active === "sbom" ? "nav-item active" : "nav-item"} aria-current={active === "sbom" ? "page" : undefined}>
        <span className="nav-glyph">▧</span> SBOM assessment
      </Link>
      {active === "detail" ? (
        <>
          <div className="side-label">CURRENT INCIDENT</div>
          <div className="nav-item active"><span className="nav-glyph">⌁</span> Evidence detail</div>
        </>
      ) : null}
      <div className="sidebar-footer">
        <span className={dotClass} />
        <span><strong>READ-ONLY RESEARCH UI</strong><small>{subtitle}</small></span>
      </div>
    </aside>
  );
}
