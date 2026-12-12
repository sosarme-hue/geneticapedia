<?php
// Instala (o quita) el recuadro «Hoy · Geneticapedia» en las fichas enf/ de Medicapedia.
// Uso: /_geneticapedia/instalar.php?ok=1 para instalar; ?quitar=1 para quitarlo. Se puede repetir sin duplicar.
header('Content-Type: text/plain; charset=utf-8');
$quitar = isset($_GET['quitar']);
if (!isset($_GET['ok']) && !$quitar) { echo "Añade ?ok=1 para instalar o ?quitar=1 para quitar.\n"; exit; }
$B = json_decode(file_get_contents(__DIR__ . '/bloques.json'), true);
$root = realpath(__DIR__ . '/..');
$A = '<!--geneticapedia-->'; $Z = '<!--/geneticapedia-->';
$hechas = 0; $iguales = 0; $faltan = []; $sinsitio = [];
foreach ($B['paginas'] as $ruta => $bloque) {
    if (!preg_match('#^(en/|ca/)?enf/[a-z0-9-]+\.html$#', $ruta)) continue;
    $f = $root . '/' . $ruta;
    if (!is_file($f)) { $faltan[] = $ruta; continue; }
    $s = file_get_contents($f); $o = $s;
    $i = strpos($s, $A); $j = strpos($s, $Z);
    if ($i !== false && $j !== false && $j > $i) $s = substr($s, 0, $i) . substr($s, $j + strlen($Z));
    if (!$quitar) {
        $nuevo = $A . $bloque . $Z;
        $k = strpos($s, '<section class="fuentes">');
        if ($k === false) $k = strpos($s, '</main>');
        if ($k === false) { $sinsitio[] = $ruta; continue; }
        $s = substr($s, 0, $k) . $nuevo . substr($s, $k);
    }
    if ($s === $o) { $iguales++; continue; }
    $tmp = $f . '.tmp-gen';
    if (file_put_contents($tmp, $s) !== false && rename($tmp, $f)) $hechas++;
}
echo ($quitar ? "Quitadas: " : "Instaladas: ") . "$hechas\nSin cambios: $iguales\nNo existen: " . count($faltan) . "\nSin sitio: " . count($sinsitio) . "\n";
foreach (array_merge($faltan, $sinsitio) as $r) echo " - $r\n";
