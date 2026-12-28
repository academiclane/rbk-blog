<?php
/* Slim installer: fetches ONLY site/, home/index.html, favicons and itself
   via GitHub tree+raw, never the whole repo zip (queue/video/media is
   hundreds of MB and made the old zip download time out). Pins branch zip
   is images-only and kept. Self-updates from deploy/pull.php. */
header('Content-Type: text/plain; charset=utf-8');
@set_time_limit(240);
$here = __DIR__; $www = dirname($here); $log = $here . '/last.log';
function say($m){global $log;file_put_contents($log,date('c').' '.$m."\n",FILE_APPEND);echo $m,"\n";}
if(@filesize($log)>200000){@unlink($log);}
$lock=$here.'/last.run';
if(file_exists($lock)&&time()-filemtime($lock)<300){echo "skipped: ran less than 5 minutes ago\n";exit(0);}
touch($lock);
function fetch($url){
  if(function_exists('curl_init')){
    $c=curl_init($url);
    curl_setopt_array($c,[CURLOPT_RETURNTRANSFER=>true,CURLOPT_FOLLOWLOCATION=>true,CURLOPT_TIMEOUT=>60,CURLOPT_USERAGENT=>'rbk-blog-pull',CURLOPT_HTTPHEADER=>['Accept: application/vnd.github+json']]);
    $d=curl_exec($c);$code=curl_getinfo($c,CURLINFO_HTTP_CODE);curl_close($c);
    if($code==200&&$d!==false)return $d;
  }
  if(ini_get('allow_url_fopen')){$d=@file_get_contents($url);if($d!==false)return $d;}
  return false;
}
$treeJson=fetch('https://api.github.com/repos/academiclane/rbk-blog/git/trees/main?recursive=1');
$tree=$treeJson?json_decode($treeJson,true):null;
if(!$tree||empty($tree['tree'])){say('tree fetch failed');exit(1);}
$raw='https://raw.githubusercontent.com/academiclane/rbk-blog/main/';
$tmp=$here.'/tmp_'.getmypid();@mkdir($tmp,0755,true);
$n=0;$home=false;$self=false;$favicons=[];
foreach($tree['tree'] as $e){
  if(($e['type']??'')!=='blob')continue;
  $path=$e['path'];
  if($path==='home/index.html'){$home=fetch($raw.$path);continue;}
  if($path==='deploy/pull.php'){$self=fetch($raw.$path);continue;}
  if(preg_match('#^content/(favicon\.svg|favicon-32\.png|apple-touch-icon\.png|favicon\.ico)(\.b64)?$#',$path,$m)){
    $d=fetch($raw.$path);if($d===false)continue;
    if(!empty($m[2])){$dec=base64_decode(preg_replace('/\s+/','',$d),true);if($dec!==false&&strlen($dec)>100)$favicons[$m[1]]=$dec;}
    elseif(strlen($d)>100)$favicons[$m[1]]=$d;
    continue;
  }
  if(strpos($path,'site/')!==0)continue;
  $rel=substr($path,5);
  if(strpos($rel,'..')!==false)continue;
  if(!preg_match('#^((blog|templates|gis|supplier-esg-questionnaire|cbam-importer|contractor-hse-p6|iso-audit-ready|checklists)/[A-Za-z0-9._/-]+|privacy\.html|sitemap\.xml|robots\.txt|favicon\.svg|favicon-32\.png|apple-touch-icon\.png|favicon\.ico)$#',$rel))continue;
  if(!preg_match('#\.(html|xml|json|jpg|jpeg|png|webp|css|txt|pdf|svg|ico)$#i',$rel))continue;
  $d=fetch($raw.$path);if($d===false){say("fetch failed $rel");continue;}
  $dest=$tmp.'/'.$rel;@mkdir(dirname($dest),0755,true);
  file_put_contents($dest,$d);$n++;
}
function rrm($d){if(!is_dir($d))return;foreach(scandir($d) as $f){if($f==='.'||$f==='..')continue;$p="$d/$f";is_dir($p)?rrm($p):unlink($p);}rmdir($d);}
if($n<3||!file_exists($tmp.'/blog/feed.xml')||!file_exists($tmp.'/blog/index.html')){say("incomplete build ($n files)");rrm($tmp);exit(1);}
$old=$www.'/blog_old';rrm($old);
if(is_dir($www.'/blog'))rename($www.'/blog',$old);
if(!rename($tmp.'/blog',$www.'/blog')){if(is_dir($old))rename($old,$www.'/blog');say('swap failed');exit(1);}
foreach(['privacy.html','sitemap.xml','robots.txt','favicon.svg','favicon-32.png','apple-touch-icon.png','favicon.ico'] as $rf){if(file_exists("$tmp/$rf"))copy("$tmp/$rf","$www/$rf");}
foreach($favicons as $ff=>$bytes){file_put_contents("$www/$ff",$bytes);}
foreach(['gis','supplier-esg-questionnaire','cbam-importer','contractor-hse-p6','iso-audit-ready','checklists','templates'] as $sec){
  if(!is_dir("$tmp/$sec"))continue;
  $so="$www/{$sec}_old";rrm($so);
  if(is_dir("$www/$sec"))rename("$www/$sec",$so);
  if(!rename("$tmp/$sec","$www/$sec")){if(is_dir($so))rename($so,"$www/$sec");say("$sec swap failed");}
  rrm($so);
}
if($home!==false&&strlen($home)>50000&&stripos($home,'</html>')!==false&&strpos($home,'Rasool Bux Khoso')!==false){
  $cur=@file_get_contents($www.'/index.html');
  if($cur!==$home){if($cur!==false)file_put_contents($here.'/index.prev.html',$cur);
    file_put_contents($www.'/index.html.new',$home);rename($www.'/index.html.new',$www.'/index.html');say('homepage updated');}
}
/* Pin images: images-only branch zip */
$pz=$here.'/pins.zip';$pok=false;
if(function_exists('curl_init')){$fh=fopen($pz,'w');$c=curl_init('https://codeload.github.com/academiclane/rbk-blog/zip/refs/heads/pin-images');
  curl_setopt_array($c,[CURLOPT_FILE=>$fh,CURLOPT_FOLLOWLOCATION=>true,CURLOPT_TIMEOUT=>150,CURLOPT_USERAGENT=>'rbk-blog-pull']);
  $pok=curl_exec($c)&&curl_getinfo($c,CURLINFO_HTTP_CODE)==200;curl_close($c);fclose($fh);}
$pn=0;
if($pok&&filesize($pz)>1000){$z=new ZipArchive();if($z->open($pz)===true){@mkdir($www.'/blog/pins/img',0755,true);
  for($i=0;$i<$z->numFiles;$i++){$name=$z->getNameIndex($i);
    if(!preg_match('#^rbk-blog-pin-images/img/([0-9]{4}-[0-9]{2}-[0-9]{2}-[A-Za-z0-9_-]+\.jpg)$#',$name,$mm))continue;
    file_put_contents($www.'/blog/pins/img/'.$mm[1],$z->getFromIndex($i));$pn++;}
  $z->close();}@unlink($pz);}
rrm($old);rrm($tmp);
say("ok, $n files installed, $pn pin images");
if($self!==false&&strlen($self)>3000&&strpos($self,'<?php')===0&&strpos($self,'site/')!==false){
  $cur=@file_get_contents(__FILE__);
  if($cur!==false&&$cur!==$self){file_put_contents($here.'/pull.prev.php',$cur);
    file_put_contents($here.'/pull.php.new',$self);rename($here.'/pull.php.new',__FILE__);say('installer self-updated');}
}
