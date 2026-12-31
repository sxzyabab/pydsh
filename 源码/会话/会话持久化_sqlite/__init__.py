'SQLite 会话持久化服务：把协调器接上段存储，写路径与租约全部复用本地实现'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from ..会话持久化 import 会话持久化,持久化协调器,会话快照
lazy from ..会话持久化 import 持久化错误,会话持久化未找到错误,会话已存在错误,会话删除不支持错误
lazy from ..会话持久化 import 修订工具
lazy from ..会话持久化_jsonl import 会话写租约
lazy from ..会话持久化_jsonl import 产物路径工具
lazy from ..会话持久化_jsonl import jsonl写者登记#写者登记与物理介质无关
lazy from .配置 import sqlite持久化配置,包名
lazy from .编解码 import 物化创建头
lazy from .存储 import sqlite存储
lazy from .句柄 import sqlite会话句柄
lazy from . import 配置,编解码,存储,句柄,帧
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..会话持久化_jsonl import 会话写租约
    from ..会话持久化 import 撕裂标记 as 撕裂标记类型

__all__=['包名','sqlite会话持久化','sqlite持久化配置','会话持久化_sqlite插件']


class sqlite会话持久化(会话持久化):
    '事件按段存进一个 SQLite 库；租约与协调器沿用 JSONL 后端的那一套'

    def __init__(自身,上下文:上下文,配置值:sqlite持久化配置):
        '按配置登记存储、写者登记与协调器'
        super().__init__(上下文)
        自身.数据库路径=配置值.数据库路径
        自身.旧根=配置值.旧根 if 配置值.旧根 is not None else os.path.dirname(配置值.数据库路径)
        自身._存储=sqlite存储(配置值.数据库路径,配置值.每帧事件数,'none')
        自身.写者登记=jsonl写者登记('session-persistence-sqlite')
        自身.协调器=持久化协调器(上下文,自身.造后端(),{
            'preparedSessionCacheSize':配置值.冷读容量,
            'writeBatchMaxDelayMs':配置值.写批延迟,
        })

    def 造后端(自身)->object:
        '把段存储交给协调器。接口与 JSONL 后端一致，只是物理介质不同'
        持有=自身

        class 后端:
            '协调器耐久原语（SQLite 段）'
            name='session-persistence-sqlite'

            def locate(自身,会话头:dict)->dict:
                '定位产物。SQLite 没有独立日志路径，只报库文件'
                return {'kind':'sqlite','path':持有.数据库路径}

            def loadStored(自身,标识:str,信号:object=None)->dict|None:
                '加载一条完整会话'
                return 持有._存储.载入(标识)

            def readStoredRevision(自身,标识:str,信号:object=None)->object:
                '读修订串'
                修订=持有._存储.修订(标识)
                return None if 修订 is None else 修订工具.会话持久化修订(修订)

            def appendBatch(自身,会话头:dict,批次:list,已物化:bool,继承事件数:int,信号:object=None):
                '追加一批。未落盘的第一次写入就是创建'
                持有._存储.追加(会话头['id'],会话头,批次,已物化,继承事件数)
                return None

            def commitRepair(自身,会话头:dict,撕裂标记:撕裂标记类型|None,关闭事件:list,信号:object=None):
                'SQLite 事务保证没有撕裂尾；只需补写协调器合成的关闭事件'
                继承=会话头['inheritedEventCount'] if 'inheritedEventCount' in 会话头 else 0
                持有._存储.追加(会话头['id'],会话头,list(关闭事件),True,继承)
                return None

            def list(自身,信号:object=None)->list:
                '列出可解析会话头'
                return [快照.会话头 for 快照 in 持有._存储.列举()]

            def close(自身):
                '关掉库'
                持有._存储.关闭()

        return 后端()

    def 创建(自身,会话头:dict,选项:dict|None=None)->sqlite会话句柄:
        '创建新已存会话并取得写所有权。未落盘直至首次追加或刷盘'
        继承=0
        if 选项 is not None and 'inheritedEventCount' in 选项:
            继承=选项['inheritedEventCount']
        快照=物化创建头(会话头,继承)
        if 自身.写者登记.有挂起(快照['id']) or 自身._存储.库().是否存在(快照['id']):
            raise 会话已存在错误(快照['id'])
        自身.写者登记.登记已创建(快照,继承)
        自身.协调器.创建核心(快照)
        return 自身.写者登记.收养(sqlite会话句柄(自身,快照['id'],快照,'write',继承,False))

    def 打开(自身,标识:str,访问:str,选项:dict|None=None)->sqlite会话句柄:
        '打开已存会话。写打开取租约'
        挂起=自身.写者登记.挂起项(标识)

        #读打开：未落盘的挂起会话直接交句柄，否则读库
        if 访问=='read':
            if 挂起 is not None:
                return 自身.写者登记.收养(
                    sqlite会话句柄(自身,标识,挂起.会话头,'read',挂起.继承事件数,False))
            已存=自身._存储.载入(标识)
            if 已存 is None:
                raise 会话持久化未找到错误(标识)
            return 自身.写者登记.收养(
                sqlite会话句柄(自身,标识,已存['meta'],'read',已存['inheritedEventCount'],True))

        #写打开取租约；失败时先释租再放回写声明
        自身.写者登记.声明写(标识)
        租约=None
        try:
            已存=自身._存储.载入(标识)
            if 已存 is None:
                raise 会话持久化未找到错误(标识)
            目录名=已存['meta']['cwd'] if 'cwd' in 已存['meta'] else None
            目录=产物路径工具.会话目录(自身.旧根,目录名,标识)
            租约=会话写租约.取得(目录,标识)
            自身.协调器.登记已打开(标识,已存)
            return 自身.写者登记.收养(sqlite会话句柄(
                自身,标识,已存['meta'],'write',已存['inheritedEventCount'],True,租约))
        except BaseException as 错误:
            释错=None
            try:
                if 租约 is not None:
                    租约.释放()
            except BaseException as 原始:
                释错=原始
            自身.写者登记.释放声明(标识)
            if 释错 is not None:
                raise ExceptionGroup(f'会话 {标识!r} 写打开失败且释租也失败',[错误,释错])
            raise

    def 观察(自身,标识:str,选项:dict|None=None)->dict|None:
        '只看元数据，不读事件'
        挂起=自身.写者登记.挂起项(标识)
        if 挂起 is not None:
            return 会话快照(挂起.会话头,挂起.修订).转字典()
        快照=自身._存储.观察(标识)
        if 快照 is None:
            return None
        return 快照.转字典()

    def 列出(自身,选项:dict|None=None)->list:
        '列举已物化产物与本进程挂起会话'
        快照列表=[项.转字典() for 项 in 自身._存储.列举()]
        见过={快照['header']['id'] for 快照 in 快照列表}
        for 标识,条目 in 自身.写者登记.挂起条目():
            if 标识 not in 见过:
                快照列表.append(会话快照(条目.会话头,条目.修订).转字典())
        return 快照列表

    def 列出快照(自身,信号:object=None)->list:
        '列举快照。信号只影响调用方，SQLite 列举本身是同步的'
        return 自身.列出()

    def 能力(自身)->dict:
        'SQLite 后端不提供会话删除'
        return {'delete':False}

    def 预留删除(自身,标识:str,选项:dict|None=None)->object:
        '报告不支持删除时，预留一律拒绝'
        raise 会话删除不支持错误(标识)

    def 定位(自身,会话头:dict)->dict:
        'SQLite 没有每会话独立产物，返回库文件'
        return {'kind':'sqlite','path':自身.数据库路径}

    def 检查(自身,标识:str,信号:object=None)->dict:
        '检查一份已存会话，不提交恢复'
        return 自身.协调器.检查(标识,信号)

    def 经协调器追加(自身,句柄:sqlite会话句柄,批次:tuple|list):
        '句柄要落盘时走这里：协调器是唯一游标主人'
        自身.协调器.追加经句柄(句柄.id,批次)

    def 持久化头(自身,会话头:dict,继承事件数:int):
        '为显式刷过的空会话写一份只有头的会话'
        自身._存储.追加(会话头['id'],会话头,[],False,继承事件数)
        自身.写者登记.已物化(会话头['id'])

    def 释放句柄(自身,句柄:sqlite会话句柄,已物化:bool):
        '关闭时释放簿记'
        自身.写者登记.释放(句柄,已物化)

    def 取得写租约(自身,会话头:dict)->会话写租约:
        '为正在落盘的会话取得跨进程写锁'
        目录名=会话头['cwd'] if 'cwd' in 会话头 else None
        目录=产物路径工具.会话目录(自身.旧根,目录名,会话头['id'])
        return 会话写租约.取得(目录,会话头['id'])


class 会话持久化_sqlite插件:
    '挂上 SQLite 持久化服务'
    依赖=['sessions']#与其它后端一样只依赖会话运行时
    Config=sqlite持久化配置

    def __init__(自身,上下文:上下文,配置值:sqlite持久化配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        if 上下文.获取服务('sessionPersistence',False) is not None:
            raise 持久化错误('session-persistence-sqlite: 已经有别的后端占用了 sessionPersistence')
        sqlite会话持久化(上下文,自身.配置值)

default=会话持久化_sqlite插件