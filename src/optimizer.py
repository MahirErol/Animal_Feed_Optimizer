"""
Cattle Feed Ration Optimizer using Linear Programming

Clean linear model:
- Decision vars: kg/day/animal of each feed for each cow type
- Objective: minimize total daily cost for the herd
- Constraints: total feed, min protein, min energy, min calcium
"""

from typing import Dict, Optional
import warnings

import pandas as pd
import pulp


class FeedOptimizer:
    """
    Linear programming optimizer for cattle feed rations.

    Assumptions (ÖNEMLİ – Excel için):
    ----------------------------------
    feeds_df columns:
        - Feed       : string, yem adı
        - Cost       : TL / kg
        - Protein    : protein miktarı / kg (örn: g/kg veya kg/kg, sen ne seçersen)
        - Energy     : enerji / kg (örn: MJ/kg)
        - Calcium    : kalsiyum / kg (örn: g/kg veya kg/kg)

    cow_types_df columns:
        - Type         : inek tipi adı (örn: 'Süt', 'Gebe', 'Besi')
        - ProteinNeed  : bir ineğin günlük min. protein ihtiyacı (aynı birim!)
        - EnergyNeed   : bir ineğin günlük min. enerji ihtiyacı (aynı birim!)
        - CalciumNeed  : bir ineğin günlük min. kalsiyum ihtiyacı (aynı birim!)
        - TotalFeedKG  : bir ineğin günlük toplam yem miktarı (kg/gün)
        - Count        : bu tipten inek sayısı (adet)

    MODEL:
        Karar değişkeni:
            x_{i,j}  = cow type j için yem i miktarı (kg / gün / hayvan)

        Amaç:
            Minimize  sum_j sum_i (Cost_i * x_{i,j} * Count_j)

        Kısıtlar (her j):
            sum_i x_{i,j}              = TotalFeedKG_j
            sum_i Protein_i * x_{i,j}  >= ProteinNeed_j
            sum_i Energy_i  * x_{i,j}  >= EnergyNeed_j
            sum_i Calcium_i * x_{i,j}  >= CalciumNeed_j
            x_{i,j} >= 0
    """

    def __init__(self, feeds_df: pd.DataFrame, cow_types_df: pd.DataFrame):
        self.feeds_df = feeds_df.copy()
        self.cow_types_df = cow_types_df.copy()

        self._validate_inputs()

        self.problem: Optional[pulp.LpProblem] = None
        self.decision_vars: Dict = {}
        self.solution: Optional[Dict] = None
        self.status: Optional[str] = None

    # -------------------------
    # Validation
    # -------------------------
    def _validate_inputs(self) -> None:
        """Check columns, positivity, NaNs."""

        required_feed_cols = ["Feed", "Cost", "Protein", "Energy", "Calcium", "Category"]
        missing_feed = [c for c in required_feed_cols if c not in self.feeds_df.columns]
        if missing_feed:
            raise ValueError(f"feeds_df eksik kolon(lar): {missing_feed}")

        required_cow_cols = [
            "Type",
            "ProteinNeed",
            "EnergyNeed",
            "CalciumNeed",
            "TotalFeedKG",
            "Count",
        ]
        missing_cow = [c for c in required_cow_cols if c not in self.cow_types_df.columns]
        if missing_cow:
            raise ValueError(f"cow_types_df eksik kolon(lar): {missing_cow}")

        numeric_feed_cols = ["Cost", "Protein", "Energy", "Calcium"]
        if (self.feeds_df[numeric_feed_cols] <= 0).any().any():
            raise ValueError("feeds_df içinde 0 veya negatif değer var (Cost/Protein/Energy/Calcium).")

        numeric_cow_cols = ["ProteinNeed", "EnergyNeed", "CalciumNeed", "TotalFeedKG", "Count"]
        if (self.cow_types_df[numeric_cow_cols] <= 0).any().any():
            raise ValueError("cow_types_df içinde 0 veya negatif değer var.")

        if self.feeds_df[numeric_feed_cols].isna().any().any():
            raise ValueError("feeds_df içinde NaN var. Tüm sayısal alanlar dolu olmalı.")

        if self.cow_types_df[numeric_cow_cols].isna().any().any():
            raise ValueError("cow_types_df içinde NaN var. Tüm sayısal alanlar dolu olmalı.")

        # Validate Category column
        if self.feeds_df["Category"].isna().any():
            raise ValueError("feeds_df içinde Category kolonunda NaN var. Tüm yemlerin kategorisi belirtilmeli.")
        
        valid_categories = ["Roughage", "Concentrate"]
        invalid_cats = self.feeds_df[~self.feeds_df["Category"].isin(valid_categories)]
        if not invalid_cats.empty:
            raise ValueError(f"Geçersiz Category değerleri: {invalid_cats['Category'].unique().tolist()}. Sadece 'Roughage' (Kaba Yem) veya 'Concentrate' (Konsantre Yem) olabilir.")

        # indexleri biraz temizleyelim
        self.feeds_df = self.feeds_df.reset_index(drop=True)
        self.cow_types_df = self.cow_types_df.reset_index(drop=True)

    # -------------------------
    # Model Build
    # -------------------------
    def build_model(self) -> None:
        """Kurulan matematiksel modele göre LP problemi oluştur."""

        self.problem = pulp.LpProblem("Cattle_Feed_Optimization", pulp.LpMinimize)

        feed_names = self.feeds_df["Feed"].tolist()
        cow_types = self.cow_types_df["Type"].tolist()

        # Karar değişkenleri: x[feed, cow_type] >= 0
        self.decision_vars = pulp.LpVariable.dicts(
            "x",
            (feed_names, cow_types),
            lowBound=0,
            cat="Continuous",
        )

        # Amaç fonksiyonu: toplam maliyet
        cost_series = self.feeds_df.set_index("Feed")["Cost"]
        count_series = self.cow_types_df.set_index("Type")["Count"]

        objective = pulp.lpSum(
            cost_series[f] * self.decision_vars[f][c] * count_series[c]
            for f in feed_names
            for c in cow_types
        )
        self.problem += objective, "Total_Daily_Cost"

        # Kısıtlar: her inek tipi için
        protein = self.feeds_df.set_index("Feed")["Protein"]
        energy = self.feeds_df.set_index("Feed")["Energy"]
        calcium = self.feeds_df.set_index("Feed")["Calcium"]

        for _, cow_row in self.cow_types_df.iterrows():
            ctype = cow_row["Type"]
            T = cow_row["TotalFeedKG"]
            P_need = cow_row["ProteinNeed"]
            E_need = cow_row["EnergyNeed"]
            K_need = cow_row["CalciumNeed"]

            # 1) Toplam yem miktarı (kg/gün)
            self.problem += (
                pulp.lpSum(self.decision_vars[f][ctype] for f in feed_names) == T,
                f"TotalFeed_{ctype}",
            )

            # 2) Protein kısıtı
            self.problem += (
                pulp.lpSum(protein[f] * self.decision_vars[f][ctype] for f in feed_names)
                >= P_need,
                f"Protein_{ctype}",
            )

            # 3) Enerji kısıtı
            self.problem += (
                pulp.lpSum(energy[f] * self.decision_vars[f][ctype] for f in feed_names)
                >= E_need,
                f"Energy_{ctype}",
            )

            # 4) Kalsiyum kısıtı
            self.problem += (
                pulp.lpSum(calcium[f] * self.decision_vars[f][ctype] for f in feed_names)
                >= K_need,
                f"Calcium_{ctype}",
            )

            # 5) Feed diversity constraints: max percentage per feed
            if ctype in ["Süt", "Gebe"]:
                max_percentage = 0.7
            elif ctype == "Besi":
                max_percentage = 0.8
            else:
                max_percentage = 0.8  # default
            
            for f in feed_names:
                self.problem += (
                    self.decision_vars[f][ctype] <= max_percentage * T,
                    f"MaxFeed_{f}_{ctype}",
                )

            # 6) Roughage/Concentrate ratio constraints
            category_series = self.feeds_df.set_index("Feed")["Category"]
            roughage_feeds = [f for f in feed_names if category_series[f] == "Roughage"]
            
            if roughage_feeds:
                roughage_total = pulp.lpSum(self.decision_vars[f][ctype] for f in roughage_feeds)
                
                if ctype == "Süt":
                    # Roughage between 40-60% of TotalFeedKG
                    self.problem += (roughage_total >= 0.4 * T, f"MinRoughage_{ctype}")
                    self.problem += (roughage_total <= 0.6 * T, f"MaxRoughage_{ctype}")
                elif ctype == "Gebe":
                    # Roughage between 50-70% of TotalFeedKG
                    self.problem += (roughage_total >= 0.5 * T, f"MinRoughage_{ctype}")
                    self.problem += (roughage_total <= 0.7 * T, f"MaxRoughage_{ctype}")
                elif ctype == "Besi":
                    # Roughage between 10-30% of TotalFeedKG
                    self.problem += (roughage_total >= 0.1 * T, f"MinRoughage_{ctype}")
                    self.problem += (roughage_total <= 0.3 * T, f"MaxRoughage_{ctype}")

    # -------------------------
    # Solve
    # -------------------------
    def solve(self, solver: Optional[pulp.LpSolver] = None) -> Dict:
        """
        Solve the LP model.

        Returns:
            {
                'status': 'Optimal' / 'Infeasible' / 'Unbounded' / ...
                'message': str,
                'results': {
                    'feed_amounts': DataFrame (cowType x feed),
                    'total_daily_cost': float,
                    'cost_per_cow_type': dict[cowType -> cost],
                    'decision_vars': nested dict
                } or None
            }
        """
        if self.problem is None:
            raise ValueError("Model henüz kurulmadı. Önce build_model() çağırmalısın.")

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.problem.solve(solver if solver else pulp.PULP_CBC_CMD(msg=0))

        self.status = pulp.LpStatus[self.problem.status]

        if self.problem.status == pulp.LpStatusOptimal:
            result = self._extract_solution()
            self.solution = result
            return result

        elif self.problem.status == pulp.LpStatusInfeasible:
            infeasible_msg = self._analyze_infeasibility()
            return {
                "status": "Infeasible",
                "message": f"Çözüm bulunamadı. {infeasible_msg}",
                "results": None,
            }

        elif self.problem.status == pulp.LpStatusUnbounded:
            return {
                "status": "Unbounded",
                "message": "Problem unbounded. Modelde üst sınırlar veya bazı kısıtlar eksik.",
                "results": None,
            }

        else:
            return {
                "status": self.status,
                "message": f"Çözücü status: {self.status}",
                "results": None,
            }

    # -------------------------
    # Extract Solution
    # -------------------------
    def _extract_solution(self) -> Dict:
        feed_names = self.feeds_df["Feed"].tolist()
        cow_types = self.cow_types_df["Type"].tolist()

        # x_{i,j} değerlerini nested dict ve DataFrame olarak çıkaralım
        solution_dict: Dict[str, Dict[str, float]] = {}
        for c in cow_types:
            solution_dict[c] = {}
            for f in feed_names:
                val = self.decision_vars[f][c].varValue
                solution_dict[c][f] = float(val) if val is not None else 0.0

        feed_amounts_df = pd.DataFrame(solution_dict).T
        feed_amounts_df.index.name = "CowType"

        # Maliyet hesapları
        cost_series = self.feeds_df.set_index("Feed")["Cost"]
        counts = self.cow_types_df.set_index("Type")["Count"]

        total_daily_cost = 0.0
        cost_per_cow_type: Dict[str, float] = {}

        for c in cow_types:
            c_cost = 0.0
            for f in feed_names:
                c_cost += cost_series[f] * solution_dict[c][f] * counts[c]
            cost_per_cow_type[c] = round(c_cost, 2)
            total_daily_cost += c_cost

        total_daily_cost = round(float(total_daily_cost), 2)

        return {
            "status": "Optimal",
            "message": "Optimum çözüm başarıyla bulundu.",
            "results": {
                "feed_amounts": feed_amounts_df,
                "total_daily_cost": total_daily_cost,
                "cost_per_cow_type": cost_per_cow_type,
                "decision_vars": solution_dict,
            },
        }

    # -------------------------
    # Infeasibility Analysis
    # -------------------------
    def _analyze_infeasibility(self) -> str:
        """Analyze why the problem might be infeasible."""
        feed_names = self.feeds_df["Feed"].tolist()
        messages = []
        
        for _, cow_row in self.cow_types_df.iterrows():
            cow_type = cow_row["Type"]
            total_feed_kg = cow_row["TotalFeedKG"]
            protein_need = cow_row["ProteinNeed"]
            energy_need = cow_row["EnergyNeed"]
            calcium_need = cow_row["CalciumNeed"]
            
            # Check maximum possible values
            max_protein = self.feeds_df["Protein"].max() * total_feed_kg
            max_energy = self.feeds_df["Energy"].max() * total_feed_kg
            max_calcium = self.feeds_df["Calcium"].max() * total_feed_kg
            
            if max_protein < protein_need:
                messages.append(f"{cow_type}: Protein gereksinimi ({protein_need:.1f}) çok yüksek (maksimum: {max_protein:.1f})")
            if max_energy < energy_need:
                messages.append(f"{cow_type}: Enerji gereksinimi ({energy_need:.1f}) çok yüksek (maksimum: {max_energy:.1f})")
            if max_calcium < calcium_need:
                messages.append(f"{cow_type}: Kalsiyum gereksinimi ({calcium_need:.1f}) çok yüksek (maksimum: {max_calcium:.1f})")
            
            # Check roughage constraints
            category_series = self.feeds_df.set_index("Feed")["Category"]
            roughage_feeds = [f for f in feed_names if category_series[f] == "Roughage"]
            if roughage_feeds:
                max_roughage = sum(self.feeds_df.loc[self.feeds_df["Feed"] == f, "Protein"].values[0] for f in roughage_feeds) * total_feed_kg
                if cow_type == "Süt":
                    min_roughage_need = 0.4 * total_feed_kg
                    max_roughage_need = 0.6 * total_feed_kg
                    if len(roughage_feeds) == 0:
                        messages.append(f"{cow_type}: Roughage yem yok, ancak %40-60 roughage gereksinimi var")
                elif cow_type == "Gebe":
                    min_roughage_need = 0.5 * total_feed_kg
                    max_roughage_need = 0.7 * total_feed_kg
                    if len(roughage_feeds) == 0:
                        messages.append(f"{cow_type}: Roughage yem yok, ancak %50-70 roughage gereksinimi var")
                elif cow_type == "Besi":
                    min_roughage_need = 0.1 * total_feed_kg
                    max_roughage_need = 0.3 * total_feed_kg
        
        if messages:
            return "Olası nedenler: " + "; ".join(messages)
        else:
            return "Kısıtlamalar çok sıkı. Gereksinimleri düşürmeyi, daha fazla yem türü eklemeyi veya roughage/konsantre oranlarını kontrol edin."

    # -------------------------
    # Infeasibility Analysis
    # -------------------------
    def _analyze_infeasibility(self) -> str:
        """Analyze why the problem might be infeasible."""
        feed_names = self.feeds_df["Feed"].tolist()
        messages = []
        
        for _, cow_row in self.cow_types_df.iterrows():
            cow_type = cow_row["Type"]
            total_feed_kg = cow_row["TotalFeedKG"]
            protein_need = cow_row["ProteinNeed"]
            energy_need = cow_row["EnergyNeed"]
            calcium_need = cow_row["CalciumNeed"]
            
            # Check maximum possible values
            max_protein = self.feeds_df["Protein"].max() * total_feed_kg
            max_energy = self.feeds_df["Energy"].max() * total_feed_kg
            max_calcium = self.feeds_df["Calcium"].max() * total_feed_kg
            
            if max_protein < protein_need:
                messages.append(f"{cow_type}: Protein gereksinimi ({protein_need:.1f}) çok yüksek (maksimum: {max_protein:.1f})")
            if max_energy < energy_need:
                messages.append(f"{cow_type}: Enerji gereksinimi ({energy_need:.1f}) çok yüksek (maksimum: {max_energy:.1f})")
            if max_calcium < calcium_need:
                messages.append(f"{cow_type}: Kalsiyum gereksinimi ({calcium_need:.1f}) çok yüksek (maksimum: {max_calcium:.1f})")
            
            # Check roughage availability
            category_series = self.feeds_df.set_index("Feed")["Category"]
            roughage_feeds = [f for f in feed_names if category_series[f] == "Roughage"]
            if cow_type in ["Süt", "Gebe", "Besi"] and len(roughage_feeds) == 0:
                messages.append(f"{cow_type}: Kaba yem yok, ancak kaba yem gereksinimi var")
        
        if messages:
            return "Olası nedenler: " + "; ".join(messages)
        else:
            return "Kısıtlamalar çok sıkı. Gereksinimleri düşürmeyi, daha fazla yem türü eklemeyi veya roughage/konsantre oranlarını kontrol edin."

    # -------------------------
    # Summary Table
    # -------------------------
    def get_summary(self) -> pd.DataFrame:
        """
        Özet tablo: inek tipi, sayısı, hayvan başı toplam yem, sürü maliyeti.
        app.py bunu JSON'a çevirip frontend'e gönderiyor.
        """
        if not self.solution or self.solution["status"] != "Optimal":
            return pd.DataFrame()

        results = self.solution["results"]
        feed_amounts: pd.DataFrame = results["feed_amounts"]

        rows = []
        for _, row in self.cow_types_df.iterrows():
            ctype = row["Type"]
            count = row["Count"]
            total_feed_per_animal = feed_amounts.loc[ctype].sum()
            herd_cost = results["cost_per_cow_type"][ctype]

            rows.append(
                {
                    "CowType": ctype,
                    "Count": int(count),
                    "TotalFeedPerAnimal_kg": round(float(total_feed_per_animal), 4),
                    "DailyCostPerHerd": herd_cost,
                }
            )

        return pd.DataFrame(rows)
