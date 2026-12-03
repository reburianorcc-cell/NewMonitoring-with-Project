# Automatic SitRep location views

Use your normal portal and existing Supabase Secrets. No SQL migration is required, and no database has been modified by this delivery.

Create a test dashboard and SitRep, upload all 14 CDO sample Excel files, then Apply all uploaded files. The overview reads the location columns and chooses its breakdown automatically:

- More than one region: region breakdown.
- One region, multiple provinces: province breakdown.
- One province/coverage area, multiple cities/municipalities: city/municipality breakdown.
- One city/municipality: barangay breakdown where available.
- Regional-only tables retain a regional display; missing local figures are not invented.

Region, province, city/municipality and barangay filters cascade. Cards and charts use the filtered rows. PDF summary headings use the same grouping. The original uploaded file headers remain unchanged. All XLSX data worksheets are read; _pict is the SOCOCA photo-reference worksheet and is not interpreted as records.

Updating one SitRep still updates only that report. Reports are not merged. This is a geographic view of the selected report, not role-based access control. Do not mix overlapping regional/provincial subtotals with municipality/barangay detail rows in the same numeric section: the app cannot infer which records overlap.

CDO expected persons: 3,288 overall; Cagayan de Oro 1,140; Laguindingan 948; Opol 1,200. These are synthetic data and CDO TEST COVERAGE is a fictional grouping.

Replace the portal code while keeping your private .streamlit/secrets.toml locally, then restart Streamlit. All changes in this package are confined to sitrep/ plus this guide. Existing persistence modules are unchanged.
