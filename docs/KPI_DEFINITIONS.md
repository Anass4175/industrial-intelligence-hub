# Définitions et Règles KPI — IIH V1

Tous les calculs sont centralisés dans `src/kpi_engine/`. Les interfaces et exports ne doivent jamais réimplémenter de formules indépendantes.

## 1. Temps de production
- **Temps planifié (`Scheduled Time`)** : durée totale prévue au planning (minutes).
- **Temps de production planifié (`Planned Production Time`)** : `Scheduled Time - Planned Downtime`.
- **Temps de fonctionnement (`Operating Time`)** : `Planned Production Time - Unplanned Downtime`.
- **Temps théorique (`Ideal Production Time`)** : `(Ideal Cycle Time [sec] × Total Quantity) / 60`.

## 2. Formules unitaires
- **Disponibilité** = `(Operating Time / Planned Production Time) × 100`
- **Performance** = `(Ideal Production Time / Operating Time) × 100`
  - *Règle* : si `Performance > 100 %`, la valeur n'est **pas** plafonnée ; un avertissement `PERFORMANCE_ABOVE_100` est émis.
- **Qualité** = `(Good Quantity / Total Production Quantity) × 100`
- **TRS / OEE** = `(Disponibilité / 100) × (Performance / 100) × (Qualité / 100) × 100`
- **Taux de rebut** = `(Rejected Quantity / Total Production Quantity) × 100`

## 3. Agrégation multi-lignes / multi-périodes
Les KPI agrégés sont toujours recalculés à partir des **sommes des numérateurs et dénominateurs** (jamais par moyenne arithmétique des pourcentages) :
- `Disponibilité = SUM(Operating Time) / SUM(Planned Production Time)`
- `Performance = SUM(Ideal Production Time) / SUM(Operating Time)`
- `Qualité = SUM(Good Quantity) / SUM(Total Quantity)`
- `TRS = Disponibilité agrégée × Performance agrégée × Qualité agrégée`

## 4. Dénominateurs nuls
Si un dénominateur vaut `0`, le ratio correspondant et le TRS retournent `None` (affiché `"N/A"` dans l'interface et les exports, jamais `0 %`).