<?php
/*
 * Pulls the built blog from the public GitHub repo academiclane/rbk-blog
 * and installs it into /www/blog, /www/templates, /www/gis, the persona landing
 * pages and /www/checklists (plus privacy.html, sitemap.xml, robots.txt and, when the repo has home/index.html,
 * the homepage /www/index.html). Self-updates from deploy/pull.php in the repo
 * (previous version kept as pull.prev.php), so installer fixes deploy themselves.
 * Called over HTTPS by the GitHub workflow after each build (register.it Micro has no cron).
 * Upload to /www/_deploy/pull.php. Nothing secret: it only installs public files from that repo,
 * and runs at most once every 5 minutes, so outside calls can do no harm.
 */
header('Content-Type: text/plain; charset=utf-8');
@set_time_limit(240);
$here = __DIR__;
$www = dirname($here);
$log = $here . '/last.log';
function say($m) { global $log; file_put_contents($log, date('c') . ' ' . $m . "\n", FILE_APPEND); echo $m, "\n"; }
if (@filesize($log) > 200000) { @unlink($log); }
$lock = $here . '/last.run';
if (file_exists($lock) && time() - filemtime($lock) < 300) { echo "skipped: ran less than 5 minutes ago\n"; exit(0); }
touch($lock);

$url = 'https://codeload.github.com/academiclane/rbk-blog/zip/refs/heads/main';
$zipf = $here . '/repo.zip';
$data = false;
if (function_exists('curl_init')) {
    $c = curl_init($url);
    curl_setopt_array($c, [CURLOPT_RETURNTRANSFER => true, CURLOPT_FOLLOWLOCATION => true, CURLOPT_TIMEOUT => 120, CURLOPT_USERAGENT => 'rbk-blog-pull']);
    $data = curl_exec($c);
    $code = curl_getinfo($c, CURLINFO_HTTP_CODE);
    curl_close($c);
    if ($code != 200) { $data = false; }
}
if ($data === false && ini_get('allow_url_fopen')) { $data = @file_get_contents($url); }
if (!$data || strlen($data) < 1000) { say('download failed'); exit(1); }
file_put_contents($zipf, $data);

$zip = new ZipArchive();
if ($zip->open($zipf) !== true) { say('zip open failed'); exit(1); }
$tmp = $here . '/tmp_' . getmypid();
@mkdir($tmp, 0755, true);
$prefix = 'rbk-blog-main/site/';
$n = 0;
$home = $zip->getFromName('rbk-blog-main/home/index.html');
$self = $zip->getFromName('rbk-blog-main/deploy/pull.php');
$favicons = [];
foreach (['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png', 'favicon.ico'] as $ff) {
    $plain = $zip->getFromName('rbk-blog-main/content/' . $ff);
    if ($plain !== false && strlen($plain) > 100) { $favicons[$ff] = $plain; continue; }
    $b64 = $zip->getFromName('rbk-blog-main/content/' . $ff . '.b64');
    if ($b64 !== false) { $dec = base64_decode(preg_replace('/\s+/', '', $b64), true);
        if ($dec !== false && strlen($dec) > 100) { $favicons[$ff] = $dec; } }
}
for ($i = 0; $i < $zip->numFiles; $i++) {
    $name = $zip->getNameIndex($i);
    if (strpos($name, $prefix) !== 0 || substr($name, -1) === '/') { continue; }
    $rel = substr($name, strlen($prefix));
    if (strpos($rel, '..') !== false || !preg_match('#^((blog|templates|gis|supplier-esg-questionnaire|cbam-importer|contractor-hse-p6|iso-audit-ready|checklists)/[A-Za-z0-9._/-]+|privacy\.html|sitemap\.xml|robots\.txt|favicon\.svg|favicon-32\.png|apple-touch-icon\.png|favicon\.ico)$#', $rel)) { continue; }
    if (!preg_match('#\.(html|xml|json|jpg|jpeg|png|webp|css|txt|pdf|svg|ico)$#i', $rel)) { continue; }
    $dest = $tmp . '/' . $rel;
    @mkdir(dirname($dest), 0755, true);
    file_put_contents($dest, $zip->getFromIndex($i));
    $n++;
}
$zip->close();
@unlink($zipf);
if ($n < 3 || !file_exists($tmp . '/blog/feed.xml') || !file_exists($tmp . '/blog/index.html')) { say("incomplete build ($n files)"); rrm($tmp); exit(1); }

function rrm($d) {
    if (!is_dir($d)) { return; }
    foreach (scandir($d) as $f) { if ($f === '.' || $f === '..') continue; $p = "$d/$f"; is_dir($p) ? rrm($p) : unlink($p); }
    rmdir($d);
}

$old = $www . '/blog_old';
rrm($old);
if (is_dir($www . '/blog')) { rename($www . '/blog', $old); }
if (!rename($tmp . '/blog', $www . '/blog')) { if (is_dir($old)) rename($old, $www . '/blog'); say('swap failed'); exit(1); }
if (file_exists($tmp . '/privacy.html')) { copy($tmp . '/privacy.html', $www . '/privacy.html'); }
foreach (['sitemap.xml', 'robots.txt', 'favicon.svg', 'favicon-32.png', 'apple-touch-icon.png', 'favicon.ico'] as $rf) { if (file_exists("$tmp/$rf")) { copy("$tmp/$rf", "$www/$rf"); } }
foreach ($favicons as $ff => $bytes) { file_put_contents("$www/$ff", $bytes); }
foreach (['gis', 'supplier-esg-questionnaire', 'cbam-importer', 'contractor-hse-p6', 'iso-audit-ready', 'checklists'] as $sec) {
    if (!is_dir("$tmp/$sec")) { continue; }
    $so = "$www/{$sec}_old"; rrm($so);
    if (is_dir("$www/$sec")) { rename("$www/$sec", $so); }
    if (!rename("$tmp/$sec", "$www/$sec")) { if (is_dir($so)) rename($so, "$www/$sec"); say("$sec swap failed"); }
    rrm($so);
}
if (is_dir($tmp . '/templates')) {
    $told = $www . '/templates_old';
    rrm($told);
    if (is_dir($www . '/templates')) { rename($www . '/templates', $told); }
    if (!rename($tmp . '/templates', $www . '/templates')) { if (is_dir($told)) rename($told, $www . '/templates'); say('templates swap failed'); }
    rrm($told);
}
// Homepage: only a complete page is accepted; the previous one is kept as index.prev.html
if ($home !== false && strlen($home) > 50000 && stripos($home, '</html>') !== false && strpos($home, 'Rasool Bux Khoso') !== false) {
    $cur = @file_get_contents($www . '/index.html');
    if ($cur !== $home) {
        if ($cur !== false) { file_put_contents($here . '/index.prev.html', $cur); }
        file_put_contents($www . '/index.html.new', $home);
        rename($www . '/index.html.new', $www . '/index.html');
        say('homepage updated');
    }
}
// Pinterest pin images: published on the 'pin-images' branch (last few days only)
$pz = $here . '/pins.zip';
$pok = false;
if (function_exists('curl_init')) {
    $fh = fopen($pz, 'w');
    $c = curl_init('https://codeload.github.com/academiclane/rbk-blog/zip/refs/heads/pin-images');
    curl_setopt_array($c, [CURLOPT_FILE => $fh, CURLOPT_FOLLOWLOCATION => true, CURLOPT_TIMEOUT => 150, CURLOPT_USERAGENT => 'rbk-blog-pull']);
    $pok = curl_exec($c) && curl_getinfo($c, CURLINFO_HTTP_CODE) == 200;
    curl_close($c);
    fclose($fh);
}
$pn = 0;
if ($pok && filesize($pz) > 1000) {
    $z = new ZipArchive();
    if ($z->open($pz) === true) {
        @mkdir($www . '/blog/pins/img', 0755, true);
        for ($i = 0; $i < $z->numFiles; $i++) {
            $name = $z->getNameIndex($i);
            if (!preg_match('#^rbk-blog-pin-images/img/([0-9]{4}-[0-9]{2}-[0-9]{2}-[A-Za-z0-9_-]+\.jpg)$#', $name, $mm)) { continue; }
            file_put_contents($www . '/blog/pins/img/' . $mm[1], $z->getFromIndex($i));
            $pn++;
        }
        $z->close();
    }
    @unlink($pz);
}
rrm($old);
rrm($tmp);
say("ok, $n files installed, $pn pin images");
// Self-update: install deploy/pull.php from the repo so installer fixes take
// effect on the next run without a manual upload. Only a plausible complete
// installer is accepted; the current one is kept as pull.prev.php.
if ($self !== false && strlen($self) > 3000 && strpos($self, '<?php') === 0
    && strpos($self, 'rbk-blog-main/site/') !== false) {
    $cur = @file_get_contents(__FILE__);
    if ($cur !== false && $cur !== $self) {
        file_put_contents($here . '/pull.prev.php', $cur);
        file_put_contents($here . '/pull.php.new', $self);
        rename($here . '/pull.php.new', __FILE__);
        say('installer self-updated');
    }
}
