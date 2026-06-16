"""sil — CSCO Strategy Intelligence Layer (v1)

Three unified capabilities:
  - Strategy Optimizer: extract winning patterns from PnL history
  - Portfolio Intelligence: optimal allocation across strategies
  - Auto Research Agent: propose new strategy hypotheses
"""
from .optimizer import StrategyOptimizer, StrategySignal
from .portfolio import PortfolioIntelligence, PortfolioAllocation
from .research import AutoResearchAgent
from .report import SILReportBuilder
