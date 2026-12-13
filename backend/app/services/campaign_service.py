import hashlib
import re
import uuid
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
import networkx as nx
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session
from app.models.threat_intel import (
    CampaignCluster,
    CampaignRelationship,
    MaskedEntityFingerprint,
    ScamReport,
)

URL_RE = re.compile(r"(https?://[^\s<>\"'()]+|www\.[^\s<>\"'()]+)", re.IGNORECASE)
PHONE_RE = re.compile(r"(?:\+91[\-\s]?)?[6-9]\d{9}\b")
UPI_RE = re.compile(r"\b[a-zA-Z0-9._-]{2,64}@[a-zA-Z]{2,24}\b")


def mask_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)[-10:]
    return f"+91-{digits[:2]}****{digits[-4:]}" if len(digits) == 10 else "***masked***"


def mask_upi(upi: str) -> str:
    local, bank = upi.split("@", 1)
    prefix = local[:3] if len(local) > 3 else local[:1]
    return f"{prefix}***@{bank}"


def hash_identifier(val: str) -> str:
    return hashlib.sha256(val.strip().lower().encode("utf-8")).hexdigest()[:32]


def extract_masked_entities(text: str) -> Dict[str, Any]:
    urls = URL_RE.findall(text or "")
    domains: List[str] = []
    for u in urls:
        cand = u if u.lower().startswith(("http://", "https://")) else f"https://{u}"
        host = (urlparse(cand).hostname or "").lower()
        if host and host not in domains:
            domains.append(host)

    raw_phones = list(dict.fromkeys(PHONE_RE.findall(text or "")))
    masked_phones = []
    phone_hashes = []
    for ph in raw_phones:
        digits = re.sub(r"\D", "", ph)[-10:]
        masked_phones.append(mask_phone(ph))
        phone_hashes.append((mask_phone(ph), hash_identifier(digits)))

    email_domains = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com"}
    raw_upis = [
        u for u in dict.fromkeys(UPI_RE.findall(text or ""))
        if "." not in u.split("@", 1)[1] and u.split("@", 1)[1].lower() not in email_domains
    ]
    masked_upis = []
    upi_hashes = []
    for u in raw_upis:
        m = mask_upi(u)
        masked_upis.append(m)
        upi_hashes.append((m, hash_identifier(u)))

    # Redact raw phone/UPI from stored summary
    masked_summary = text[:320]
    for ph in raw_phones:
        masked_summary = masked_summary.replace(ph, mask_phone(ph))
    for u in raw_upis:
        masked_summary = masked_summary.replace(u, mask_upi(u))

    return {
        "domains": domains,
        "masked_phones": masked_phones,
        "phone_hashes": phone_hashes,
        "masked_upis": masked_upis,
        "upi_hashes": upi_hashes,
        "masked_summary": masked_summary,
    }


def _compute_text_embeddings(texts: List[str]) -> np.ndarray:
    """Use SentenceTransformers if locally cached, else deterministic TF-IDF normalized vectors."""
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
        return np.asarray(model.encode(texts, normalize_embeddings=True), dtype=np.float32)
    except Exception:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        mat = vec.fit_transform(texts)
        return mat.toarray().astype(np.float32)


def rebuild_campaign_clusters(db: Session, include_demo: bool = True) -> List[Dict[str, Any]]:
    """
    Correlate scam reports across modalities using NetworkX over shared domains,
    hashed phones, hashed UPIs, perceptual hashes, and semantic similarity.
    """
    q = db.query(ScamReport).filter(ScamReport.consent_for_intel == True)
    if not include_demo:
        q = q.filter(ScamReport.is_demo_synthetic == False)
    reports = q.filter(ScamReport.moderation_status.in_(["verified", "pending_verification"])).all()

    # Clear & recompute non-static clusters cleanly for consistency
    db.query(CampaignRelationship).delete()
    db.query(CampaignCluster).delete()
    db.commit()

    if len(reports) < 2:
        return []

    G = nx.Graph()
    for r in reports:
        G.add_node(r.id, report=r)

    fp_map: Dict[int, Dict[str, set[str]]] = {}
    for r in reports:
        fp_map[r.id] = {
            "domain": set(r.extracted_domains or []),
            "phone": {fp.fingerprint_hash for fp in r.fingerprints if fp.entity_type == "phone_hash"},
            "upi": {fp.fingerprint_hash for fp in r.fingerprints if fp.entity_type == "upi_hash"},
            "phash": {r.perceptual_hash} if r.perceptual_hash else set(),
        }

    texts = [f"{r.scam_category} {r.masked_summary} {r.description}" for r in reports]
    embs = _compute_text_embeddings(texts)
    sim_matrix = cosine_similarity(embs)

    edges_buffer = []
    for i in range(len(reports)):
        for j in range(i + 1, len(reports)):
            r1, r2 = reports[i], reports[j]
            # Never merge synthetic demo reports with real user reports
            if r1.is_demo_synthetic != r2.is_demo_synthetic:
                continue

            signals = []
            evidences = []

            shared_dom = fp_map[r1.id]["domain"] & fp_map[r2.id]["domain"]
            if shared_dom:
                signals.append("shared_domain")
                evidences.append(f"Domain: {', '.join(sorted(shared_dom))}")

            shared_ph = fp_map[r1.id]["phone"] & fp_map[r2.id]["phone"]
            if shared_ph:
                signals.append("shared_phone")
                evidences.append(f"Masked phone match ({', '.join(r1.masked_phones[:1]) or 'hashed'})")

            shared_upi = fp_map[r1.id]["upi"] & fp_map[r2.id]["upi"]
            if shared_upi:
                signals.append("shared_upi")
                evidences.append(f"Masked UPI match ({', '.join(r1.masked_upis[:1]) or 'hashed'})")

            shared_phash = fp_map[r1.id]["phash"] & fp_map[r2.id]["phash"]
            if shared_phash:
                signals.append("perceptual_hash_match")
                evidences.append("Matching media perceptual hash")

            sem_sim = float(sim_matrix[i, j])
            if sem_sim >= 0.42:
                signals.append("semantic_similarity")
                evidences.append(f"Claim similarity ({sem_sim:.2f})")

            # Require either an explicit identifier match or high semantic similarity + same category
            if signals and (len(signals) >= 1 and (any(s != "semantic_similarity" for s in signals) or (sem_sim >= 0.55 and r1.scam_category == r2.scam_category))):
                G.add_edge(r1.id, r2.id, signals=signals, evidence="; ".join(evidences), similarity=sem_sim)
                edges_buffer.append((r1.id, r2.id, signals, "; ".join(evidences), sem_sim))

    clusters_out = []
    for comp in nx.connected_components(G):
        if len(comp) < 2:
            continue
        comp_reports = [G.nodes[nid]["report"] for nid in comp]
        subG = G.subgraph(comp)
        all_signals = sorted({s for _, _, d in subG.edges(data=True) for s in d["signals"]})
        modalities = sorted({r.modality for r in comp_reports})
        categories = [r.scam_category for r in comp_reports]
        top_cat = max(set(categories), key=categories.count)
        is_demo = all(r.is_demo_synthetic for r in comp_reports)

        non_semantic = [s for s in all_signals if s != "semantic_similarity"]
        if len(non_semantic) >= 2 or (len(comp_reports) >= 3 and len(non_semantic) >= 1):
            strength = "High"
        elif len(non_semantic) == 1:
            strength = "Moderate"
        else:
            strength = "Low"

        masked_ids = sorted(
            {*(d for r in comp_reports for d in (r.extracted_domains or []))}
            | {*(p for r in comp_reports for p in (r.masked_phones or []))}
            | {*(u for r in comp_reports for u in (r.masked_upis or []))}
        )

        verified_cnt = sum(1 for r in comp_reports if r.moderation_status == "verified")
        ver_status = "Verified Demo Cluster" if is_demo else ("Verified" if verified_cnt >= 2 else "Pending Review")

        cluster = CampaignCluster(
            cluster_uid=f"CMP-{uuid.uuid4().hex[:8].upper()}",
            campaign_category=top_cat,
            title=f"{'[DEMO] ' if is_demo else ''}{top_cat} Cross-Modal Cluster ({len(comp_reports)} incidents)",
            summary=(
                f"Correlated {len(comp_reports)} incidents across {', '.join(modalities)} via {', '.join(all_signals)}. "
                "Note: Shared identifiers indicate correlation for investigation, not criminal proof on their own."
            ),
            modalities=modalities,
            report_count=len(comp_reports),
            matching_signals=all_signals,
            masked_identifiers=masked_ids[:10],
            correlation_strength=strength,
            verification_status=ver_status,
            recommended_precautions=[
                "Do not pay upfront deposits or share OTPs/UPI PINs with matching domains or handles.",
                "Verify offers independently on official company portals.",
                "Report related incidents with evidence on 1930 or cybercrime.gov.in.",
            ],
            is_demo_synthetic=is_demo,
        )
        db.add(cluster)
        db.flush()

        for u, v, d in subG.edges(data=True):
            db.add(
                CampaignRelationship(
                    cluster_id=cluster.id,
                    source_report_id=u,
                    target_report_id=v,
                    edge_type=d["signals"][0],
                    masked_evidence=d["evidence"][:220],
                    similarity_score=round(float(d["similarity"]), 3),
                )
            )
        clusters_out.append(cluster)

    db.commit()
    return get_threat_intel_payload(db, include_demo=include_demo)["clusters"]


def create_scam_report_entry(
    db: Session,
    *,
    user_id: Optional[int],
    modality: str,
    scam_category: str,
    description: str,
    evidence_text: str = "",
    perceptual_hash: Optional[str] = None,
    consent_for_intel: bool = False,
    detection_record_id: Optional[int] = None,
    moderation_status: str = "pending_verification",
    is_demo_synthetic: bool = False,
) -> ScamReport:
    combined = f"{description}\n{evidence_text}"
    ents = extract_masked_entities(combined)

    report = ScamReport(
        report_uid=f"RPT-{uuid.uuid4().hex[:8].upper()}",
        user_id=user_id,
        detection_record_id=detection_record_id,
        modality=modality,
        scam_category=scam_category,
        description=description[:2000],
        masked_summary=ents["masked_summary"],
        moderation_status=moderation_status,
        consent_for_intel=consent_for_intel,
        is_demo_synthetic=is_demo_synthetic,
        extracted_domains=ents["domains"],
        masked_phones=ents["masked_phones"],
        masked_upis=ents["masked_upis"],
        perceptual_hash=perceptual_hash,
    )
    db.add(report)
    db.flush()

    for d in ents["domains"]:
        db.add(MaskedEntityFingerprint(report_id=report.id, entity_type="domain", masked_value=d, fingerprint_hash=hash_identifier(d)))
    for masked_ph, h_ph in ents["phone_hashes"]:
        db.add(MaskedEntityFingerprint(report_id=report.id, entity_type="phone_hash", masked_value=masked_ph, fingerprint_hash=h_ph))
    for masked_u, h_u in ents["upi_hashes"]:
        db.add(MaskedEntityFingerprint(report_id=report.id, entity_type="upi_hash", masked_value=masked_u, fingerprint_hash=h_u))
    if perceptual_hash:
        db.add(MaskedEntityFingerprint(report_id=report.id, entity_type="phash", masked_value=perceptual_hash, fingerprint_hash=perceptual_hash))

    db.commit()
    db.refresh(report)
    return report


def seed_demo_campaigns(db: Session) -> None:
    """Seed clearly labelled synthetic hackathon demonstration incidents for Demo 5."""
    if db.query(ScamReport).filter(ScamReport.is_demo_synthetic == True).count() > 0:
        return

    # Demo Campaign 1: Cross-modal Fake Job Recruitment Scam (SMS + Image Poster + Video Reel)
    create_scam_report_entry(
        db,
        user_id=None,
        modality="text",
        scam_category="Fake Job Offer",
        description="[SYNTHETIC DEMO] Fake WFH recruitment SMS offering Rs 4500/day for video likes, asking Rs 2000 security fee via UPI.",
        evidence_text="Apply at http://careers-vip-task.example.xyz/join Pay Rs 2000 to taskdesk@okicici or call +919876543210",
        consent_for_intel=True,
        moderation_status="verified",
        is_demo_synthetic=True,
    )
    create_scam_report_entry(
        db,
        user_id=None,
        modality="image",
        scam_category="Fake Job Offer",
        description="[SYNTHETIC DEMO] Fraudulent recruitment poster screenshot extracted via OCR promising no-interview MNC job.",
        evidence_text="OCR extracted: Instant onboarding! Deposit refundable Rs 2000 to taskdesk@okicici via http://careers-vip-task.example.xyz/poster",
        perceptual_hash="demo_job_poster_phash_01",
        consent_for_intel=True,
        moderation_status="verified",
        is_demo_synthetic=True,
    )
    create_scam_report_entry(
        db,
        user_id=None,
        modality="video",
        scam_category="Fake Job Offer",
        description="[SYNTHETIC DEMO] Short recruitment reel urging viewers to deposit registration fee on VIP task portal.",
        evidence_text="Transcript & OCR: Earn daily! Contact +919876543210 and visit http://careers-vip-task.example.xyz/reel",
        consent_for_intel=True,
        moderation_status="verified",
        is_demo_synthetic=True,
    )

    # Demo Campaign 2: Fake KYC + UPI QR Lure (Text + QR)
    create_scam_report_entry(
        db,
        user_id=None,
        modality="text",
        scam_category="Fake KYC Request",
        description="[SYNTHETIC DEMO] Fake bank KYC suspension SMS directing user to lookalike domain.",
        evidence_text="Your account KYC expires in 2 hours! Update at http://sbi-kyc-verify.example.xyz/pan",
        consent_for_intel=True,
        moderation_status="verified",
        is_demo_synthetic=True,
    )
    create_scam_report_entry(
        db,
        user_id=None,
        modality="qr",
        scam_category="Fake KYC Request",
        description="[SYNTHETIC DEMO] QR poster encoding the same fake KYC phishing portal.",
        evidence_text="http://sbi-kyc-verify.example.xyz/qr-scan",
        consent_for_intel=True,
        moderation_status="verified",
        is_demo_synthetic=True,
    )
    rebuild_campaign_clusters(db, include_demo=True)


def get_threat_intel_payload(db: Session, include_demo: bool = False) -> Dict[str, Any]:
    q_reports = db.query(ScamReport).filter(ScamReport.consent_for_intel == True)
    q_clusters = db.query(CampaignCluster)
    if not include_demo:
        q_reports = q_reports.filter(ScamReport.is_demo_synthetic == False)
        q_clusters = q_clusters.filter(CampaignCluster.is_demo_synthetic == False)

    reports = q_reports.order_by(ScamReport.created_at.desc()).limit(50).all()
    clusters = q_clusters.order_by(CampaignCluster.report_count.desc()).all()

    nodes = []
    edges = []
    seen_nodes = set()

    for r in reports:
        n_id = f"R-{r.id}"
        nodes.append({
            "id": n_id,
            "node_type": "incident",
            "label": f"{r.modality.upper()}: {r.scam_category}",
            "modality": r.modality,
            "scam_category": r.scam_category,
            "is_demo_synthetic": r.is_demo_synthetic,
            "moderation_status": r.moderation_status,
            "masked_summary": r.masked_summary,
        })
        seen_nodes.add(n_id)

        for d in (r.extracted_domains or []):
            d_id = f"DOM-{d}"
            if d_id not in seen_nodes:
                nodes.append({"id": d_id, "node_type": "domain", "label": d})
                seen_nodes.add(d_id)
            edges.append({"source": n_id, "target": d_id, "type": "contains_domain"})

        for ph in (r.masked_phones or []):
            p_id = f"PH-{ph}"
            if p_id not in seen_nodes:
                nodes.append({"id": p_id, "node_type": "phone", "label": ph})
                seen_nodes.add(p_id)
            edges.append({"source": n_id, "target": p_id, "type": "contains_phone"})

        for u in (r.masked_upis or []):
            u_id = f"UPI-{u}"
            if u_id not in seen_nodes:
                nodes.append({"id": u_id, "node_type": "upi", "label": u})
                seen_nodes.add(u_id)
            edges.append({"source": n_id, "target": u_id, "type": "contains_upi"})

    for c in clusters:
        for rel in c.relationships:
            edges.append({
                "source": f"R-{rel.source_report_id}",
                "target": f"R-{rel.target_report_id}",
                "type": rel.edge_type,
                "evidence": rel.masked_evidence,
            })

    # Category counts & timeline from actual DB records
    cat_counts: Dict[str, int] = {}
    for r in reports:
        cat_counts[r.scam_category] = cat_counts.get(r.scam_category, 0) + 1

    return {
        "include_demo": include_demo,
        "total_reports": len(reports),
        "total_clusters": len(clusters),
        "category_distribution": [{"category": k, "count": v} for k, v in sorted(cat_counts.items())],
        "clusters": [
            {
                "id": c.id,
                "cluster_uid": c.cluster_uid,
                "campaign_category": c.campaign_category,
                "title": c.title,
                "summary": c.summary,
                "modalities": c.modalities,
                "report_count": c.report_count,
                "matching_signals": c.matching_signals,
                "masked_identifiers": c.masked_identifiers,
                "correlation_strength": c.correlation_strength,
                "verification_status": c.verification_status,
                "recommended_precautions": c.recommended_precautions,
                "is_demo_synthetic": c.is_demo_synthetic,
            }
            for c in clusters
        ],
        "reports": [
            {
                "id": r.id,
                "report_uid": r.report_uid,
                "modality": r.modality,
                "scam_category": r.scam_category,
                "masked_summary": r.masked_summary,
                "moderation_status": r.moderation_status,
                "is_demo_synthetic": r.is_demo_synthetic,
                "extracted_domains": r.extracted_domains,
                "masked_phones": r.masked_phones,
                "masked_upis": r.masked_upis,
                "created_at": r.created_at,
            }
            for r in reports
        ],
        "graph": {"nodes": nodes, "edges": edges},
    }
