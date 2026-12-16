'宿主插件。限额走服务方法，上传路由挂在网页服务上'
from threading import Event as 事件门闩,Lock as 锁
from uuid import uuid4 as 生成标识
from ...依赖.schemastery import 正整数字段
from ...依赖.cordis import 服务
from .上传 import 创建上传处理
from .协议 import 上传路径
from .导入 import 导入导出,导入依赖,导入请求,导入限额,导入工作区
__all__=['导入服务','deepseek会话导入插件','配置']

配置={
    'maxSessions':正整数字段(
        默认值=1000,
        描述='一次导入最多写入多少份会话，按导出索引里最近更新的来选',
    ),
    'maxUploadBytes':正整数字段(
        默认值=512*1024*1024,
        描述='一次上传最大字节数。整包导入期间都留在内存里',
    ),
    'maxEntryBytes':正整数字段(
        默认值=256*1024*1024,
        描述='单条声明的解压大小上限，更大的条目不解压',
    ),
    'maxTitleBytes':正整数字段(
        默认值=80,
        描述='导入标题的 UTF-8 字节上限，与会话标题服务的 maxTitleBytes 保持一致',
    ),
}

class 导入占位:
    '这一次导入占住的唯一槽'
    def __init__(自身):
        '停止给卸下和关掉对话框用，结束等这次不再落盘'
        自身.停止=事件门闩()
        自身.结束=事件门闩()

class 导入服务(服务):
    '同一时间只跑一次导入，并回答浏览器先查的上传上限'
    def __init__(自身,上下文,配置值):
        '以 deepseekChatImport 登记服务'
        super().__init__(上下文,'deepseekChatImport')
        自身.配置=配置值
        自身.上下文=上下文
        自身.锁=锁()
        自身.进行中=None

    def 限额(自身):
        '浏览器先查的上传上限。单树里没有调用面区分'
        return {'maxUploadBytes':自身.配置['maxUploadBytes']}

    def 认领(自身):
        '占住槽。已经有一次在跑时没有结果'
        with 自身.锁:
            if 自身.进行中 is not None:
                return None
            占位=导入占位()
            自身.进行中=占位
            return 占位

    def 释放(自身,占位):
        '放开槽。卸下那边等的就是这一下'
        with 自身.锁:
            if 自身.进行中 is 占位:
                自身.进行中=None
        占位.结束.set()

    def 停下(自身):
        '卸下时停掉正在写的那一次，并等到它不再落盘'
        with 自身.锁:
            占位=自身.进行中
        if 占位 is None:
            return
        占位.停止.set()
        占位.结束.wait()

    def 导入归档(自身,字节,工作区实体,进度,占位):
        '把一份压缩包写进这个工作区实体'
        上下文=自身.上下文

        def 仍在(标识):
            '注册表里还有这个工作区'
            return 上下文.workspaceRegistry.获取(标识) is not None

        def 生成():
            '会话、消息和工具调用各自一个新标识'
            return str(生成标识())

        def 警告(消息):
            '跳过的对话和没存下的图片'
            上下文.日志.警告(消息)

        def 挂上(会话标识,实体=工作区实体):
            '把已存会话记进这个工作区'
            实体.挂接会话(会话标识)

        依赖=导入依赖(
            上下文.sessionPersistence,
            上下文.get('sessionProjectionCache'),
            上下文.get('attachments'),
            仍在,
            生成,
            警告,
            占位.停止,
        )
        限额=导入限额(
            自身.配置['maxSessions'],
            自身.配置['maxEntryBytes'],
            自身.配置['maxTitleBytes'],
        )
        工作区=导入工作区(工作区实体.id,工作区实体.路径,挂上)
        return 导入导出(依赖,导入请求(字节,工作区,限额,进度))

class deepseek会话导入插件:
    '挂上服务和上传路由。卸下时先停导入再摘路由'
    依赖=['sessionPersistence','workspaceRegistry','webServer']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        导入服务实例=导入服务(上下文,配置值)

        def 挂路由():
            '上传路由挂在网页服务上'
            return 上下文.webServer.登记获取({
                'path':上传路径,
                'methods':['POST'],
                'fetch':创建上传处理(导入服务实例),
            })

        上下文.副作用(挂路由,'deepseek-chat-import: upload route')

        def 停导入():
            '置位停止并等到这次不再落盘'
            导入服务实例.停下()

        def 挂导入():
            '这条副作用的拆除器负责停掉正在跑的导入'
            return 停导入

        上下文.副作用(挂导入,'deepseek-chat-import: running import')

default=deepseek会话导入插件
