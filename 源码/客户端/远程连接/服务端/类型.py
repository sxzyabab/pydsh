'浏览器登录邀请与配对的公开数据结构。本包用 dict，不另造品牌类型'

__all__=[
    '不可达主机','不受信主机','可用','登录状态','配对决定','配对决定结果','配对状态',
]

不可达主机='unreachable-host'
不受信主机='untrusted-host'
可用='available'

登录状态=('none','pending','used','expired','cancelled','replaced')
配对决定=('allow','deny')
配对决定结果=('approved','denied','unavailable')
配对状态=('pending','denied','cancelled','expired','slow-down','completed','unavailable')
