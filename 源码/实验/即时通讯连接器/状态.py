'im_connector 存储域：每个机器人一条记录。密钥是凭据记录，从不放这里'
from ...存储.存储域 import 定义域,域表
from .类型 import 域名称,域版本,机器人记录模式

__all__=['连接器域声明']

连接器域声明=定义域({
    'name':域名称,
    'version':域版本,
    'tables':{
        'bots':域表(机器人记录模式),
    },
})
