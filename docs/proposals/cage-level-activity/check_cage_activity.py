"""HCMO #45 proposal; not an upstream release or normative vocabulary.

Run with Python, rdflib==7.1.4, pyshacl==0.30.1:
    python check_cage_activity.py /path/to/HCMO-v0.4.1

The original partner query is run unmodified. Native shape validation here is
a targeted regression; it does not replace HCMO's full release checks.
"""
from hashlib import sha1
from pathlib import Path
import sys

PINNED_FILES = {
    "queries/cq-social-interaction-partners.rq": "4471a286ee94a40faad6b96959cf3b2ba8cc59c6",
    "shapes/hcm-shapes.ttl": "18ff68a6bf080c790506f984e0ce4eaf361111cd",
}

SHAPES = """
@prefix p: <urn:hcmo-cage-proposal:> .
@prefix h: <https://w3id.org/hcmo/ontology/hcm#> .
@prefix o: <https://w3id.org/hcmo/ontology/hcm/obs#> .
@prefix s: <http://www.w3.org/ns/sosa/> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

p:CageActivityShape a sh:NodeShape ;
  sh:targetClass p:CageActivityObservation ;
  sh:class s:Observation ;
  sh:not [ sh:class o:BehaviorObservation ] ;
  sh:property [ sh:path s:hasFeatureOfInterest ; sh:class h:MonitoredEnclosure ;
                sh:minCount 1 ; sh:maxCount 1 ] ;
  sh:property [ sh:path s:hasSimpleResult ; sh:datatype xsd:integer ;
                sh:minInclusive 0 ; sh:minCount 1 ; sh:maxCount 1 ] ;
  sh:property [ sh:path [ sh:alternativePath
      (o:involvesSubject o:hasInitiator o:hasRecipient) ] ; sh:maxCount 0 ] .
"""

FIXTURE = """
@prefix p: <urn:hcmo-cage-proposal:> .
@prefix x: <urn:hcmo-cage-fixture:> .
@prefix h: <https://w3id.org/hcmo/ontology/hcm#> .
@prefix b: <https://w3id.org/hcmo/ontology/hcm/bio#> .
@prefix o: <https://w3id.org/hcmo/ontology/hcm/obs#> .
@prefix t: <https://w3id.org/hcmo/ontology/hcm/tech#> .
@prefix s: <http://www.w3.org/ns/sosa/> .

x:cage a h:MonitoredEnclosure .
x:camera a t:Sensor .
x:A a b:Subject . x:B a b:Subject .
x:A p:fixtureHousing x:cage .
x:B p:fixtureHousing x:cage .
x:events a s:ObservableProperty .
x:read1 a p:CageActivityObservation, s:Observation ;
  s:hasFeatureOfInterest x:cage ; s:observedProperty x:events ;
  s:madeBySensor x:camera ; s:hasSimpleResult 12 ;
  p:from "2026-01-01T10:00:00Z" ; p:to "2026-01-01T10:05:00Z" ;
  p:unit "event count" ; p:evidence x:syntheticFile .
x:read2 a p:CageActivityObservation, s:Observation ;
  s:hasFeatureOfInterest x:cage ; s:observedProperty x:events ;
  s:madeBySensor x:camera ; s:hasSimpleResult 0 ;
  p:from "2026-01-01T10:05:00Z" ; p:to "2026-01-01T10:10:00Z" ;
  p:unit "event count" ; p:evidence x:syntheticFile .
x:gap p:coverage "outage" ; s:hasFeatureOfInterest x:cage ;
  p:from "2026-01-01T10:10:00Z" ; p:to "2026-01-01T10:15:00Z" .
"""
EVENT = """
@prefix x: <urn:hcmo-cage-fixture:> .
@prefix b: <https://w3id.org/hcmo/ontology/hcm/bio#> .
@prefix o: <https://w3id.org/hcmo/ontology/hcm/obs#> .
@prefix s: <http://www.w3.org/ns/sosa/> .
x:group a b:InteractingGroup ; b:hasMember x:A, x:B .
x:result a o:BehaviorResult ; o:hasBehaviorType "approach" .
x:event a o:BehaviorObservation ; s:hasFeatureOfInterest x:group ;
  s:hasResult x:result ; s:madeBySensor x:camera ; o:occursIn x:cage ;
  o:hasInitiator x:A ; o:hasRecipient x:B .
"""

def git_blob(data):
    return sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def run(root):
    from rdflib import Graph, Namespace, RDF
    from pyshacl import validate

    loaded = {}
    for path, digest in PINNED_FILES.items():
        data = (Path(root) / path).read_bytes()
        if git_blob(data) != digest:
            raise ValueError(f"{path}: unexpected Git blob")
        loaded[path] = data.decode()
    query = loaded["queries/cq-social-interaction-partners.rq"]
    upstream = Graph().parse(data=loaded["shapes/hcm-shapes.ttl"], format="turtle")
    candidate = Graph().parse(data=SHAPES, format="turtle")
    x = Namespace("urn:hcmo-cage-fixture:")
    p = Namespace("urn:hcmo-cage-proposal:")
    s = Namespace("http://www.w3.org/ns/sosa/")
    o = Namespace("https://w3id.org/hcmo/ontology/hcm/obs#")

    def fixture():
        return Graph().parse(data=FIXTURE, format="turtle")

    def rows(graph):
        return {(r.subject, r.partner, str(r.role)) for r in graph.query(query)}

    graph = fixture()
    assert validate(graph, shacl_graph=candidate, inference="none")[0]
    assert set(graph.subjects(RDF.type, p.CageActivityObservation)) == {x.read1, x.read2}
    assert [int(graph.value(i, s.hasSimpleResult)) for i in (x.read1, x.read2)] == [12, 0]
    assert str(graph.value(x.gap, p.coverage)) == "outage"
    assert graph.value(x.gap, s.hasSimpleResult) is None
    assert not rows(graph)
    graph.parse(data=EVENT, format="turtle")
    assert rows(graph) == {(x.A, x.B, "initiator"), (x.B, x.A, "recipient")}
    # Apply the released behaviour shape to a genuine social observation alone:
    # full released SHACL would also target sparse enclosure/sensor fixtures.
    assert validate(graph, shacl_graph=upstream, use_shapes=[o.BehaviorObservationShape],
                    focus_nodes=[x.event], advanced=True, inference="none")[0]
    # Unsafe remapping: retype a cage aggregate as a social event of the co-housed
    # pair, with no evidence of an actual interaction or of roles.
    graph.remove((x.event, None, None))
    graph.add((x.read1, RDF.type, o.BehaviorObservation))
    graph.set((x.read1, s.hasFeatureOfInterest, x.group))
    graph.add((x.read1, s.hasResult, x.result))
    assert rows(graph) == {(x.A, x.B, "participant"), (x.B, x.A, "participant")}
    assert not validate(graph, shacl_graph=candidate, inference="none")[0]
    print("PASS: cage aggregate, zero, outage, directed event, unsafe remap")


if __name__ == "__main__":
    run(sys.argv[1])
