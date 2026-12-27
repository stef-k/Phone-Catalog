# Phone Catalog 2.0

[Ελληνικά](README.el.md) · [User and administrator guide](docs/guide.md) · [Downloads](https://github.com/stef-k/Phone-Catalog/releases)

Phone Catalog is a Greek telephone directory for a Windows x64 PC or a small
office network. Run it on one computer and open it in a browser. The directory
works offline, with no separate installation of Python, SQLite or Office.

Type part of a name, phone number or location to narrow the list instantly.
You can even find **Άγγελος** by typing **angelos**. Anyone with access can
browse and export the **entire directory** to Excel. A single administrator
password protects additions, edits and deletions.

## Get started

- **Joining an existing directory?** Open the address provided by your
  administrator. You only need a browser.
- **Starting a new directory?** Choose a 2.0 release from
  [Downloads](https://github.com/stef-k/Phone-Catalog/releases).
  Verify `Katalogos.zip` against `SHA256SUMS` and extract the whole ZIP.
  In `Katalogos`, double-click `run.cmd`. Check the proposed data folder
  before approving an empty catalog with `yes`, then set your password.
- **Bringing existing records?** Start with the [migration and restore guide](UPGRADE.md).
  Keep a separate copy of the old installation and its data.

**Offline help** is in `Katalogos\Help.html`. Double-click it to read the
Greek and English guides in your browser, even when the server is stopped.

## Learn more

- [Using and managing Phone Catalog](docs/guide.md) covers search, Excel,
  editing, LAN access, automatic startup and troubleshooting.
- [Convert an Access database](migration/README.md) or
  [move, back up and restore a catalog](UPGRADE.md).
- [Build from source](https://github.com/stef-k/Phone-Catalog/blob/main/docs/configuration.md)
  · [License](LICENSE)
