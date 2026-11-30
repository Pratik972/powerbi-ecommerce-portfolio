# If the PBIP does not open cleanly

The model definition here is hand-written TMDL. If Power BI Desktop shows a
formatting/definition error when you open `EcommerceSales.pbip`, you do not lose the
work — rebuild the model from these two artefacts in about two minutes.

## Fallback A — paste the model as TMDL (fastest)

1. Power BI Desktop → new blank file.
2. **View → TMDL view** (Preview feature: File → Options and settings → Options →
   Preview features → *TMDL view*).
3. Paste the contents of the files below, in this order, into the TMDL editor and
   click **Apply** after each:
   `definition/expressions.tmdl` → `definition/tables/Customer.tmdl` →
   `Product.tmdl` → `Date.tmdl` → `Sales.tmdl` → `_Measures.tmdl` →
   `definition/relationships.tmdl`.
4. If `DataFolder` fails, just run `Transform data` and set the parameter to your
   local `data/` path.

## Fallback B — recreate the tables in Power Query

Each table's `partition ... source =` block in the TMDL files is plain M code. In
Desktop: **Home → Transform data → New source → Blank query → Advanced Editor**, paste
the `let ... in ...` part, rename the query to the table name, set the column types,
then **Close & Apply**, then recreate the three relationships in Model view:
`Sales[CustomerID] → Customer[CustomerID]`, `Sales[ProductID] → Product[ProductID]`,
`Sales[OrderDate] → Date[Date]`.

## Fallback C — measures only

`dax/measures.md` has every measure as copy-paste DAX with its format string.

## Also check

- **Data source path**: the `DataFolder` parameter points at
  `C:/Projects/sql-study-plan/powerbi-ecommerce-portfolio/data/`. Moving the folder
  breaks the refresh until you update it.
- **Region settings**: if `₹` formats look wrong, the file is fine — the symbol is
  part of the format string, not the OS locale.
- **Desktop version**: PBIP + TMDL needs Power BI Desktop 2.9x or newer (2023+).
