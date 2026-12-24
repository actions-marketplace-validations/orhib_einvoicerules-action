# eInvoiceRules e-invoice validator

Validate e-invoices in your CI pipeline or from the command line. Every error comes back with its official rule ID, a plain-English explanation and the fix.

Supported formats:
- **XRechnung** 3.0 (UBL and CII)
- **ZUGFeRD / Factur-X** (the PDF with the XML embedded)
- **Peppol BIS Billing 3.0**
- any **EN 16931** invoice
- **French BR-FR rules** (XP Z12-012), applied to sales within France and to invoices that declare a French format
- **Croatian HR-BR rules** (Porezna uprava), applied to UBL invoices that declare the Croatian format
- **Dutch NLCIUS rules** (SI-UBL 2.0 and CII), applied to invoices that declare NLCIUS
- **Polish KSeF files** in the FA(3) structure

The checks use the official rule sets: EN 16931 1.3.17, XRechnung Schematron 2.6.0, Peppol BIS 3.0 and FNFE-MPE BR-FR.

## GitHub Action

```yaml
- uses: orhib/einvoicerules-action@v1
  with:
    files: |
      test/invoices/**/*.xml
      test/invoices/**/*.pdf
    api-key: ${{ secrets.EINVOICERULES_API_KEY }}
```

Every problem shows up as an annotation on the file, with the rule ID, the explanation and a link to the rule page, and the job summary gets a table of results. The step fails when any invoice has errors.

| Input | Default | Description |
|---|---|---|
| `files` | (required) | Files or glob patterns, separated by spaces, commas or new lines |
| `api-key` | (none) | API key, stored as a secret. Without one, a low hourly limit applies |
| `fail-on-warnings` | `false` | Fail on warnings too |
| `api-url` | `https://einvoicerules.com` | API base URL |

A typical use is to generate sample invoices with your invoicing code in CI, then validate them in the next step, so a code change can't silently break your e-invoices.

## Command line

The tool is a single Python 3 file with no dependencies.

```sh
curl -O https://raw.githubusercontent.com/orhib/einvoicerules-action/v1/einvoicerules.py
python3 einvoicerules.py invoice.xml invoices/*.pdf
EINVOICERULES_API_KEY=eir_... python3 einvoicerules.py --format json invoice.xml
```

The exit code is 0 when every file is valid, 1 when any file has errors, and 2 when no files matched.

```
examples/xrechnung-broken.xml: INVALID (3 errors, 1 warnings) [EN 16931 (European standard), XRechnung 3.0 (Germany)]
  error   BR-DE-15: Buyer reference (Leitweg-ID) is missing
          fix: Add a non-empty cbc:BuyerReference (UBL) or ram:ApplicableHeaderTradeAgreement/ram:BuyerReference (CII), usually containing the Leitweg-ID the buyer gave you.
          https://einvoicerules.com/rules/BR-DE-15
```

## API key

Get a free key (100 documents a month) at https://einvoicerules.com/account. Paid plans are on the [pricing page](https://einvoicerules.com/pricing). Invoices are processed in memory and never stored.

## Licence

MIT. The example invoices in `examples/` come from the [KoSIT XRechnung test suite](https://github.com/itplr-kosit/xrechnung-testsuite) (Apache 2.0). `xrechnung-broken.xml` was modified on purpose to fail.
