# TRACE

[命令枚举](enum_command.md)

第一排是上行
第二排是下行

CMD_LOGIN

```JSON
{"id":1,"action":257,"params":{"user":"admin","pwd":"admin"}}

{"id":1,"action":257,"result":{"status":0,"info":{"version":"22.11.12.57","build_date":"2026-01-12 17:06:02","code_id":"a313e5b1befd86e209ab0884f0aef684146823d8","rtime":323702518,"uptime":323725,"mask":"","mac":"","port":0,"user":"","have_encryption_lock":true,"pot_days":-1,"pot_mins":-1}}}
```

CMD_RES_ENUM_BYTYPE

```JSON
{"id":2,"action":4097,"params":[{"type":"msfusion","detail":true}]}
{"id":2,"action":4097,"result":{"status":562954248388608,"resource":[{"type":"MSFusion","detail":true}]}} 
```

CMD_RES_ENUM_BYTYPE

```JSON
{"id":3,"action":4097,"params":[{"type":"desktop","detail":true},{"type":"signal","detail":false},{"type":"scene","detail":false},{"type":"plan","detail":false}]}

{"id":3,"action":4097,"result":{"status":562954248388608,"resource":[{"type":"desktop","detail":true,"list":[{"id":"master","name":"master","type":"desktop","x":1920,"y":0,"width":7680,"height":2160,"row":2,"column":4,"total_width":9600,"total_height":2161,"cube_coordinate":[],"ext_func":{"model":"","addr":"","func":[]}}]},{"type":"signal","detail":false,"list":[{"id":"428d2928-16ae-11f1-93e5-0045e2c3e3d0","name":"《最美南京》国家卫生城市迎复审公益宣传片（正片）.mp4","type":"signal","model":"media"},{"id":"721a544e-16ae-11f1-93e5-0045e2c3e3d0","name":"13.8M.jpg","type":"signal","model":"image"},{"id":"35a0c7a4-16b3-11f1-93e6-0045e2c3e3d0","name":"八礼四仪.ppt","type":"signal","model":"ppt"},{"id":"e475931f-16e4-11f1-b687-20c19b82dc22","name":"webtest","type":"signal","model":"web"},{"id":"13984915-1832-11f1-b689-20c19b82dc22","name":"数智化内容20260305.jpg","type":"signal","model":"image"}]},{"type":"scene","detail":false,"list":[{"id":"843948d3-16b4-11f1-93e6-0045e2c3e3d0","name":"一张图片","type":"scene"}]},{"type":"plan","detail":false}]}}

```

CMD_GET_PLAN_STATUS

```JSON
{"id":4,"action":12292,"params":[]}
{"id":4,"action":12292,"result":{"status":562954248388608,"plans":[]}}
```

CMD_GET_CONFIG

```JSON
{"id":5,"action":6,"params":["hide_mode_tab","hide_plan_tab"]}

{"id":5,"action":6,"result":{"status":562954248388608,"cfg":{"hide_mode_tab":"","hide_plan_tab":""}}}
```

{"id":5,"action":6,"result":{"status":562954248388608,"cfg":{"PowerCfg":"{\"cube\":\"CR\",\"addr\":\"serial://0.0.0.0?serial=4&setting=9600,N,8,1\",\"with_cube\":false,\"with_msfusion\":false,\"secs\":5,\"cube_millsecs\":1000,\"plc_info\":[],\"enable_wol\":false,\"wol_info\":[]}","after-office-opened-delay":"5","media_library_path":"C:\\ProgramData\\MSFusion\\msfusion_upload\\","remote_library_path":"C:\\ProgramData\\MSFusion\\msfusion_upload\\media_library"}}}

CMD_GET_CONFIG

```JSON
{"id":6,"action":6,"params":["remote_library_path"]}

{"id":6,"action":6,"result":{"status":562954248388608,"cfg":{"remote_library_path":"C:\\ProgramData\\MSFusion\\msfusion_upload\\media_library"}}}
```

CMD_WINDOW_ENUM

```JSON
{"id":7,"action":8193,"params":null}
{"id":7,"action":8193,"result":{"status":562954248388608,"window":[{"left":0,"top":0,"width":7680,"height":2160,"id":"13984915-1832-11f1-b689-20c19b82dc22","name":"数智化内容20260305.jpg","type":"signal","model":"image","extradata":{"effects":"0","step":"100","time":"5000","url":"C:\\ProgramData\\MSFusion\\msfusion_upload\\media_library\\image\\数智化内容(7)(1).jpg"},"style":0,"wid":2,"mute":true,"play":true,"poll":255}]}}
```

```md
屏幕关闭：websocket 发送：

{"id":8,"action":4,"params":{"data":"screen"}}  

websocket 接收：

{"id":8,"action":4,"result":{"status":562954248388608}}

屏幕开启：websocket 发送： 

{"id":9,"action":3,"params":{"data":"screen"}}  websocket 接收： 

{"id":9,"action":3,"result":{"status":562954248388608}}

```
