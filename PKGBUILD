# Maintainer: Nathan Kramm <nathan.h.kramm@gmail.com>
pkgname=yoru
pkgver=1.2.0
pkgrel=1
pkgdesc="A pixel deer in the corner of your screen that teaches you Omarchy"
arch=('any')
url="https://github.com/nathankramm/yoru"
license=('MIT')
depends=('python' 'python-gobject' 'gtk4' 'gtk4-layer-shell' 'python-cairo' 'pango' 'glib2')
optdepends=('hyprland: focused-window context, live binding checks and the hide/show key')
install=yoru.install
source=("$pkgname-$pkgver.tar.gz::$url/archive/refs/tags/v$pkgver.tar.gz")
sha256sums=('13a8fa33ea4370625dd300c0115f2231a16f4493e3c74ed1cf85ecba0a4a4fee')

# The binary only. Starting him at login, the Super + Ctrl + Y toggle and the
# Super + Ctrl + Shift + Y swap are lines in the user's own ~/.config/hypr,
# which a package must not write; yoru.install prints them, and the README's
# by-hand section has them.
package() {
  cd "$pkgname-$pkgver"
  install -Dm755 yoru.py "$pkgdir/usr/bin/yoru"
  install -Dm644 README.md "$pkgdir/usr/share/doc/$pkgname/README.md"
  install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
