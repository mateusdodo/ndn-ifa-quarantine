import pathlib, re

HPP = 'sim/extensions/quarantine-strategy.hpp'
CPP = 'sim/extensions/quarantine-strategy.cpp'
SCN = 'sim/scenarios/ifa-arms.cpp'

text = {p: pathlib.Path(p).read_text(encoding='utf-8') for p in (HPP, CPP, SCN)}
if 's_dropFaces' in text[HPP]:
    raise SystemExit("patch do E6 ja aplicado; nada foi alterado")

def sub(path, old, new):
    n = text[path].count(old)
    assert n == 1, f"{path}: trecho encontrado {n}x (esperado 1): {old.strip()[:70]!r}"
    text[path] = text[path].replace(old, new)

# 1) estrategia: faces confirmadas como atacantes tem os Interests descartados em R1
L = text[HPP].split('\n')
idx = [i for i, l in enumerate(L) if 's_actDrops' in l]
assert len(idx) == 1, f"{HPP}: s_actDrops em {len(idx)} linhas"
ind = re.match(r'\s*', L[idx[0]]).group(0)
L[idx[0]+1:idx[0]+1] = [
    ind + 'static std::set<FaceId> s_dropFaces;   // E6: faces confirmadas como atacantes (Interests descartados em R1)',
    ind + 'static uint64_t s_confDrops;',
]
text[HPP] = '\n'.join(L)
sub(CPP, 'uint64_t QuarantineStrategy::s_actDrops = 0;\n',
    'uint64_t QuarantineStrategy::s_actDrops = 0;\nstd::set<FaceId> QuarantineStrategy::s_dropFaces;\nuint64_t QuarantineStrategy::s_confDrops = 0;\n')
sub(CPP, '  if (hasPendingOutRecords(*pitEntry)) {\n    return;\n  }\n',
r'''  if (!s_dropFaces.empty() && s_dropFaces.count(ingress.face.getId()) > 0) {   // E6: face confirmada como atacante
    ++s_confDrops;
    this->rejectPendingInterest(pitEntry);
    return;
  }

  if (hasPendingOutRecords(*pitEntry)) {
    return;
  }
''')

# 2) cenario: --confirm=K (A6C = A6 com confirmacao e liberacao pelo detector)
sub(SCN, 'uint32_t topo = 1, nUserB = 0;', 'uint32_t topo = 1, nUserB = 0, confirm = 0;')
sub(SCN, '  cmd.AddValue("userBHz", "taxa do usuario B (Poisson)", userBHz);\n',
r'''  cmd.AddValue("userBHz", "taxa do usuario B (Poisson)", userBHz);
  cmd.AddValue("confirm", "A6C (arm=6): janelas positivas em quarentena para confirmar o atacante e descarta-lo (0 = sem E6)", confirm);
''')
sub(SCN, 'static void OnUserTx(',
r'''static void InjectFlag(ifa::Detector* d, nfd::FaceId f, double t) {
  d->Inject(f, t);
}

static void OnUserTx(''')
sub(SCN, '  if (arm == 6) {   // A6:', '  if (arm == 6 && confirm == 0) {   // A6:')
sub(SCN, '  if (arm == 5) {\n    det.reset(new ifa::Detector(kWin, tMin, outDir + "/detector.csv"));\n',
r'''  if (arm == 5 || (arm == 6 && confirm > 0)) {
    det.reset(new ifa::Detector(arm == 5 ? kWin : 1000000u, tMin, outDir + "/detector.csv"));
    det->SetConfirm(arm == 6 ? confirm : 0);
''')
sub(SCN, '    g_det = det.get();\n',
r'''    g_det = det.get();
    if (arm == 6) {   // A6C: as faces marcadas entram como no A6 (atacante em t = 0, usuario em markAt), mas pelo detector
      if (rho > 0) { det->Inject(attFaceId, 0.0); for (auto& f : faceExt) det->Inject(f->getId(), 0.0); }
      Simulator::Schedule(Seconds(markAt), &InjectFlag, det.get(), faceUser->getId(), markAt);
    }
''')
sub(SCN, '<< "\\nactDrops=" << QuarantineStrategy::s_actDrops',
    '<< "\\nactDrops=" << QuarantineStrategy::s_actDrops << "\\nconfDrops=" << QuarantineStrategy::s_confDrops')
sub(SCN, '<< "\\ntopo=" << topo', '<< "\\nconfirm=" << confirm << "\\ntopo=" << topo')
sub(SCN, '<< "\\ndetFirst=" << (det ? det->Summary() : std::string("none"))',
    '<< "\\ndetFirst=" << (det ? det->Summary() : std::string("none"))\n       << "\\ndetConf=" << (det ? det->ConfSummary() : std::string("none")) << "\\ndetRel=" << (det ? det->RelSummary() : std::string("none"))')

# tudo casou: so agora grava (o patch e atomico)
for p, s in text.items():
    pathlib.Path(p).write_text(s, encoding='utf-8')
print("patch do E6 aplicado")
