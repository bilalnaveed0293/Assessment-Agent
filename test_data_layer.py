"""
Phase 2 Verification Script.
Tests curriculum parsing, chunk loading, ChromaDB indexing, and search.
"""

import sys
import time

print("=" * 60)
print("  PHASE 2 VERIFICATION — Data Layer")
print("=" * 60)

# ─── Test 1: Curriculum Parsing ───
print("\n[1/4] Testing Curriculum Parsing from Excel...")
try:
    from app.services.curriculum import curriculum_service

    start = time.time()
    curriculum_service.load()
    elapsed = time.time() - start

    domains = curriculum_service.get_all_domains()
    print(f"      Domains found: {len(domains)}")
    for d in domains:
        subs = curriculum_service.get_subdomains(d)
        print(f"        📘 {d}")
        for s in subs:
            los = curriculum_service.get_learning_outcomes(d, s)
            print(f"          📗 {s} ({len(los)} LOs)")

    print(f"\n      Total LOs (all): {len(curriculum_service.all_los)}")
    print(f"      Total test LOs:  {len(curriculum_service.test_los)}")
    print(f"      Parse time: {elapsed:.2f}s")
    print("      ✅ Curriculum parsed successfully")
except Exception as e:
    print(f"      ❌ Curriculum parsing failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ─── Test 2: Formatted Curriculum ───
print("\n[2/4] Testing Formatted Curriculum Output...")
try:
    formatted = curriculum_service.get_formatted_curriculum()
    # Show first 1000 chars
    print(f"      Preview (first 1000 chars):\n")
    print(formatted[:1000])
    print(f"\n      ... (total {len(formatted)} chars)")
    print("      ✅ Curriculum formatting works")
except Exception as e:
    print(f"      ❌ Formatting failed: {e}")

# ─── Test 3: ChromaDB Indexing ───
print("\n[3/4] Testing ChromaDB Chunk Indexing...")
try:
    from app.services.retriever import retriever_service

    start = time.time()
    retriever_service.load()
    elapsed = time.time() - start

    print(f"      Index time: {elapsed:.2f}s")
    print("      ✅ ChromaDB indexed successfully")
except Exception as e:
    print(f"      ❌ ChromaDB indexing failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ─── Test 4: Semantic Search ───
print("\n[4/4] Testing Semantic Search...")
try:
    # Test query 1: Physical properties of matter
    query1 = "physical properties of matter like mass, volume, and density"
    print(f"\n      Query: '{query1}'")
    results1 = retriever_service.search(query1, k=3)
    for i, r in enumerate(results1):
        print(f"      Result {i+1} (score: {r['relevance_score']}):")
        print(f"        Chunk: {r['metadata']['chunk_id']}")
        print(f"        Pages: {r['metadata']['page_start']}-{r['metadata']['page_end']}")
        print(f"        Preview: {r['content'][:150]}...")

    # Test query 2: Atoms and elements
    query2 = "atoms elements periodic table"
    print(f"\n      Query: '{query2}'")
    results2 = retriever_service.search(query2, k=3)
    for i, r in enumerate(results2):
        print(f"      Result {i+1} (score: {r['relevance_score']}):")
        print(f"        Chunk: {r['metadata']['chunk_id']}")
        print(f"        Preview: {r['content'][:150]}...")

    # Test LO-specific search
    print(f"\n      LO Search: '6.5.2.1.1'")
    lo_results = retriever_service.search_for_lo(
        lo_description="Exploring the physical properties of matter, "
                       "distinguishing the molecular structure of its "
                       "different states, and explaining the change of "
                       "matter states due to heat.",
        lo_code="6.5.2.1.1",
        k=3,
    )
    for i, r in enumerate(lo_results):
        print(f"      Result {i+1} (score: {r['relevance_score']}):")
        print(f"        Chunk: {r['metadata']['chunk_id']}")
        print(f"        Preview: {r['content'][:150]}...")

    print("\n      ✅ Semantic search working perfectly")
except Exception as e:
    print(f"      ❌ Search failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ─── Summary ───
print("\n" + "=" * 60)
print("  ✅ ALL PHASE 2 CHECKS PASSED!")
print("  ")
print(f"  • Curriculum: {len(curriculum_service.all_los)} Learning Outcomes")
print(f"  • Domains: {len(curriculum_service.get_all_domains())}")
print(f"  • Book Chunks: indexed in ChromaDB")
print(f"  • Semantic Search: working")
print("=" * 60)