#pragma once
// Detector por face para o braco A5 (e A5L) e, com confirmacao, para o A6C. Incluir DEPOIS de quarantine-strategy.hpp.
// A cada segundo inteiro, para cada face de consumo com dInI > 0 na janela (k-1, k]:
//   ratio = dOutD / dInI  ->  Random Forest (rf-predict.hpp)  ->  janela positiva ou negativa.
// A face e marcada suspeita apos kWin janelas positivas consecutivas, e so e reavaliada
// depois de tMin segundos marcada; se a janela reavaliada for negativa, volta ao normal.
// E6 (confirmacao): com confirmK > 0, uma face marcada que continua com confirmK janelas positivas consecutivas
// ENQUANTO esta em quarentena (a replica responde ao legitimo e nao ao atacante) e confirmada como atacante e
// passa a ter os Interests descartados em R1 (QuarantineStrategy::s_dropFaces); uma face marcada cuja razao se
// recupera e liberada depois de tMin. Inject() marca uma face de fora (oraculo ou falso positivo injetado).
#include "rf-predict.hpp"

#include <cmath>
#include <fstream>
#include <iomanip>
#include <map>
#include <set>
#include <sstream>
#include <string>

namespace ifa {

class Detector {
public:
  Detector(unsigned kWin, double tMin, const std::string& logPath)
    : m_k(kWin), m_tMin(tMin), m_confirmK(0), m_header(false), m_log(logPath.c_str())
  {
  }

  void SetConfirm(unsigned confirmK) { m_confirmK = confirmK; }

  void AddFace(nfd::FaceId id) { m_eval.insert(id); }

  // marca a face de fora do detector (A6C: oraculo para o atacante, falso positivo injetado para o usuario)
  void Inject(nfd::FaceId face, double t)
  {
    State& s = m_st[face];
    s.flagged = true;
    s.at = t;
    s.streak = 0;
    s.posRun = 0;
    s.confirmed = false;
    nfd::fw::QuarantineStrategy::s_suspects.insert(face);
    if (m_first.count(face) == 0) m_first[face] = t;
  }

  // contadores acumulados da face no instante t (chamado a cada 0,1 s, logo apos gravar o faces.csv)
  void OnSample(double t, nfd::FaceId face, double inI, double outD)
  {
    double kr = std::floor(t + 0.5);
    if (kr < 1.0 || std::fabs(t - kr) > 1e-6 || m_eval.count(face) == 0) return;

    State& s = m_st[face];
    double dIn = inI - s.pIn, dOut = outD - s.pOut;
    s.pIn = inI;
    s.pOut = outD;
    if (dIn <= 0) return;                       // face sem Interest na janela: nao avaliada

    double ratio = dOut / dIn;
    float x = static_cast<float>(ratio);
    bool pos = RfPositive(&x);

    auto& susp = nfd::fw::QuarantineStrategy::s_suspects;
    auto& drop = nfd::fw::QuarantineStrategy::s_dropFaces;
    if (!s.flagged) {
      s.streak = pos ? s.streak + 1 : 0;
      if (s.streak >= m_k) {
        s.flagged = true;
        s.at = kr;
        s.posRun = 0;
        susp.insert(face);
        if (m_first.count(face) == 0) m_first[face] = kr;
      }
    } else {
      s.posRun = pos ? s.posRun + 1 : 0;
      if (m_confirmK > 0 && !s.confirmed && s.posRun >= m_confirmK) {
        s.confirmed = true;
        drop.insert(face);
        if (m_conf.count(face) == 0) m_conf[face] = kr;
      } else if (kr - s.at >= m_tMin && !pos) {
        s.flagged = false;
        s.streak = 0;
        s.posRun = 0;
        s.confirmed = false;
        susp.erase(face);
        drop.erase(face);
        m_rel[face] = kr;
      }
    }

    if (!m_header) {
      m_log << "k,face,dInI,dOutD,ratio,pos,flagged" << (m_confirmK > 0 ? ",conf" : "") << "\n";
      m_header = true;
    }
    m_log << static_cast<long long>(kr) << "," << face << "," << static_cast<long long>(dIn) << ","
          << static_cast<long long>(dOut) << "," << std::setprecision(17) << ratio << ","
          << (pos ? 1 : 0) << "," << (s.flagged ? 1 : 0);
    if (m_confirmK > 0) m_log << "," << (s.confirmed ? 1 : 0);
    m_log << "\n";
  }

  // "face:instante;face:instante" da primeira marcacao de cada face, ou "none"
  std::string Summary() const { return Join(m_first); }
  // confirmacao (E6): instante em que cada face foi confirmada como atacante
  std::string ConfSummary() const { return Join(m_conf); }
  // liberacao: ultimo instante em que cada face voltou ao normal
  std::string RelSummary() const { return Join(m_rel); }

private:
  static std::string Join(const std::map<nfd::FaceId, double>& m)
  {
    if (m.empty()) return "none";
    std::ostringstream o;
    bool first = true;
    for (const auto& kv : m) {
      if (!first) o << ";";
      o << kv.first << ":" << kv.second;
      first = false;
    }
    return o.str();
  }

  struct State {
    double pIn = 0, pOut = 0;
    unsigned streak = 0, posRun = 0;
    bool flagged = false, confirmed = false;
    double at = 0;
  };
  unsigned m_k;
  double m_tMin;
  unsigned m_confirmK;
  bool m_header;
  std::ofstream m_log;
  std::set<nfd::FaceId> m_eval;
  std::map<nfd::FaceId, State> m_st;
  std::map<nfd::FaceId, double> m_first, m_conf, m_rel;
};

}  // namespace ifa
