<?php
header('Cache-Control: no-store');
$node = is_string($_GET['node']??null) ? substr($_GET['node'],0,100) : '';
header('Location: /doer/?view=lock&node='.rawurlencode($node), true, 303);
