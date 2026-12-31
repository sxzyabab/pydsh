'JSONL 会话持久化提供方：每会话一个不可变代文件，写入经协调器记唯一游标'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy import shutil
lazy from ....会话.会话持久化 import (
    会话持久化未找到错误,
    会话已存在错误,
    会话格式不支持错误,
    会话持久化,
    会话快照,
    持久化协调器,
    存储契约工具,
    修订工具,
)
lazy from ....内核.会话 import 会话格式版本,会话事件
lazy from ..格式.格式 import 产物路径工具, 物理头工具
lazy from ..存储与代次.租约 import 会话写租约
lazy from ..存储与代次.存储 import jsonl会话句柄, jsonl写者登记, 句柄状态
lazy from ..存储与代次.代次.身份 import 代次文件工具
lazy from .jsonl持久化配置 import jsonl持久化配置
lazy from .代次查找 import 代次查找面
lazy from .日志编解码 import 日志编解码面
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..存储与代次.租约 import 会话写租约
    from ...会话持久化 import 撕裂标记 as 撕裂标记类型

__all__=[
    '包名','jsonl会话持久化',
]

包名='@deepseek-ai/dsh-session-persistence-jsonl'


class jsonl删除预留:
    '''持有该会话跨进程写锁的删除预留。

    持有期间写打开与 create 被拒，读取照常。删除后 stat 返回 None、list 不再包含该会话。'''
    def __init__(自身,后端:object,标识:str,租约:object,目录:str|None):
        '记下后端、身份、已持租约与真实会话目录。目录为 None 表示会话本来就不存在'
        自身._后端=后端
        自身.标识=标识
        自身._租约=租约
        自身._目录=目录
        自身._已释放=False

    def 删除(自身):
        '删掉该会话的整份目录。幂等'
        if 自身._已释放:
            return
        try:
            if 自身._目录 is not None and os.path.isdir(自身._目录):
                shutil.rmtree(自身._目录)
        finally:
            自身.释放()

    def 释放(自身):
        '放开租约与写声明。幂等'
        if 自身._已释放:
            return
        自身._已释放=True
        try:
            if 自身._租约 is not None:
                自身._租约.释放()
        finally:
            自身._后端.写者登记.释放声明(自身.标识)


class jsonl会话持久化(代次查找面, 日志编解码面, 会话持久化):
    '每会话目录下不可变代文件；create/open 返回可追加的句柄'
    def __init__(自身,上下文:上下文,配置值:jsonl持久化配置):
        '按已校验的配置登记 JSONL 后端、写者登记与协调器'
        super().__init__(上下文)
        自身.根=os.path.abspath(配置值.根目录)
        自身.压缩=配置值.压缩
        冷读容量=配置值.冷读容量
        写批延迟=配置值.写批延迟
        自身.写者登记=jsonl写者登记('session-persistence-jsonl')
        自身.协调器=持久化协调器(上下文,自身.造后端(),{
            'preparedSessionCacheSize':冷读容量,#配置键是线协议，保持原文
            'writeBatchMaxDelayMs':写批延迟,
        })
        #写者登记独占每会话的写权，协调器记唯一游标

    def 造后端(自身)->object:
        '把代次感知文件 IO 原语交给协调器'
        持有=自身

        class 后端:
            '协调器耐久原语（代次路径）'
            name='session-persistence-jsonl'#诊断名

            def locate(自身,会话头:dict)->dict|None:
                '定位当代产物'
                选中=持有.查找日志(会话头['id'])
                if 选中 is None:
                    return None
                return {'kind':'jsonl','path':选中.源路径}

            def loadStored(自身,标识:str,信号:object=None)->dict|None:
                '加载已存会话（含撕裂尾元数据）'
                return 持有.加载已存日志(标识,信号)

            def readStoredRevision(自身,标识:str,信号:object=None)->object:
                '读已存修订指纹'
                选中=持有.查找日志(标识,信号)
                if 选中 is None:
                    return None
                return 修订工具.会话持久化修订(代次文件工具.从状态(os.stat(选中.源路径)).成串())

            def appendBatch(自身,会话头:dict,批次:list,已物化:bool,继承事件数:int,信号:object=None):
                '追加一批；会话头、物化标记与继承条数都由调用方给，后端不认识协调器'
                持有.持久化批次(会话头,批次,已物化,继承事件数)
                return None#无撕裂标记（撕裂在打开时记下）

            def commitRepair(自身,会话头:dict,撕裂标记:撕裂标记类型|None,关闭事件:list,信号:object=None):
                '先截断撕裂尾，再补写恢复出的完整事件与中断轮次关闭事件'
                持有.修复撕裂尾(会话头,撕裂标记,关闭事件)

            def list(自身,信号:object=None)->list:
                '列出可解析会话头'
                return [产物项.会话头 for 产物项 in 持有.列出产物(信号)]

            def close(自身):
                '后端没有要关的状态'
                return

        return 后端()

    def 创建(自身,会话头:dict,选项:dict|None=None)->jsonl会话句柄:
        '创建新已存会话并取得写所有权；未物化直至首次追加/刷盘'
        信号=选项.get('signal') if 选项 else None
        快照=存储契约工具.物化会话头(会话头)
        继承=选项.get('inheritedEventCount',0) if 选项 else 0
        物理头工具.编码头行(快照,继承 if 快照.get('isSeeded') else None)
        if 自身.写者登记.有挂起(快照['id']) or 自身.查找日志(快照['id'],信号) is not None:
            raise 会话已存在错误(快照['id'])
        自身.写者登记.登记已创建(快照,继承)
        自身.协调器.创建核心(快照)
        return 自身.写者登记.收养(jsonl会话句柄(自身,快照['id'],快照,'write',句柄状态(继承)))

    def 打开(自身,标识:str,访问:str,选项:dict|None=None)->jsonl会话句柄:
        '打开已存会话；写打开取租约'
        信号=选项.get('signal') if 选项 else None
        挂起=自身.写者登记.挂起项(标识)
        #只读不拿租约：挂起的直接交读句柄，已物化的先读日志
        if 访问=='read':
            if 挂起 is not None:
                句柄=自身.写者登记.收养(jsonl会话句柄(自身,标识,挂起.会话头,'read',
                    句柄状态(挂起.继承事件数)))
                return 句柄
            已存=自身.要求已存日志(标识,信号)
            状态=句柄状态(已存['inheritedEventCount'],已物化=True)
            return 自身.写者登记.收养(jsonl会话句柄(自身,标识,已存['meta'],'read',状态))
        #写打开先占跨进程租约，再把已物化游标交给协调器
        自身.写者登记.声明写(标识)
        租约=None
        try:
            选中=自身.查找日志(标识,信号)
            if 选中 is None:
                raise 会话持久化未找到错误(标识)
            租约=会话写租约.取得(os.path.dirname(选中.当代路径),标识)
            已存=自身.要求已存日志(标识,信号)
            自身.协调器.登记已打开(标识,已存)
            撕裂=已存.get('撕裂标记')
            句柄=自身.写者登记.收养(jsonl会话句柄(自身,标识,已存['meta'],'write',
                句柄状态(
                    已存['inheritedEventCount'],
                    已物化=True,
                    撕裂截断点=None if 撕裂 is None else 撕裂.截断到,
                    恢复尾=None if 撕裂 is None else [会话事件.从原始(记录) for 记录 in 撕裂.已恢复],
                    预热源=已存,
                ),租约))
            return 句柄
        except BaseException as 错误:
            #打开失败先放租约，再放写认领；两处都失败就捆在一起抛
            释错=None
            try:
                if 租约 is not None:
                    租约.释放()
            except BaseException as 原始:
                释错=原始
            自身.写者登记.释放声明(标识)
            if 释错 is not None:
                raise ExceptionGroup(f'会话 "{标识}"：打开写入失败，且释放锁也失败',[错误,释错])
            raise

    def 观察(自身,标识:str,选项:dict|None=None)->dict|None:
        '不取所有权观察；不读事件日志'
        信号=选项.get('signal') if 选项 else None
        挂起=自身.写者登记.挂起项(标识)
        if 挂起 is not None:
            return 会话快照(挂起.会话头,挂起.修订).转字典()
        选中=自身.查找日志(标识,信号)
        if 选中 is None:
            return None
        会话头行=自身.读取代次头(选中,标识,信号)
        if 会话头行 is None:
            return None
        try:
            身份=代次文件工具.从状态(os.stat(选中.源路径))
            修订=修订工具.会话持久化修订(身份.成串())
            if 选中.源版本<会话格式版本:
                修订=修订工具.会话持久化修订(身份.成串()+':'+自身.历史语料修订(信号))
            return 会话快照(会话头行.会话头,修订,会话头行.格式状态,身份.大小,True,True).转字典()
        except FileNotFoundError:
            return None

    def 列出(自身,选项:dict|None=None)->list:
        '列举已物化产物与本进程挂起会话'
        信号=选项.get('signal') if 选项 else None
        快照列表=[]
        见过标识=set()
        挂起=list(自身.写者登记.挂起条目())
        产物列表=自身.列出产物(信号)
        语料修订=None
        for 产物 in 产物列表:
            if 产物.源版本<会话格式版本:
                语料修订=自身.历史语料修订(信号)
                break
        for 产物 in 产物列表:
            try:
                身份=代次文件工具.从状态(os.stat(产物.路径))
                见过标识.add(产物.会话头['id'])
                修订=修订工具.会话持久化修订(身份.成串())
                if 产物.源版本<会话格式版本 and 语料修订 is not None:
                    修订=修订工具.会话持久化修订(身份.成串()+':'+语料修订)
                快照列表.append(会话快照(产物.会话头,修订,产物.格式状态,身份.大小,True,True).转字典())
            except FileNotFoundError:
                continue
        for 标识,条目 in 挂起:
            if 标识 not in 见过标识:
                快照列表.append(会话快照(条目.会话头,条目.修订).转字典())
        return 快照列表

    def 列出快照(自身,信号:object=None)->list:
        '列出快照（兼容旧名）'
        return 自身.列出({'signal':信号} if 信号 is not None else None)

    def 解析当代日志(自身,标识:str,信号:object=None)->str|None:
        '解析当代代产物路径；历史未发布时为 None'
        选中=自身.查找日志(标识,信号)
        if 选中 is None:
            return None
        if 选中.源版本==会话格式版本:
            return 选中.源路径
        if 选中.源版本<会话格式版本:
            return None#未发布
        raise 会话格式不支持错误(#未来版本
            f'会话 {标识!r} 的存盘格式是 v{选中.源版本}，本构建只支持 v{会话格式版本}',
            {'kind':'jsonl','path':选中.源路径},
        )

    def 读取已存日志(自身,路径:str,期望标识:str,信号:object=None)->dict:
        '读取并校验 path 处已存日志'
        with open(路径,'rb') as 文件:
            原始=文件.read()
        解码=自身.解码日志字节(原始,信号)
        存储契约工具.断言已存标识(期望标识,解码['meta'])
        存储契约工具.断言版本(解码['meta'],{'kind':'jsonl','path':路径})
        存储契约工具.校验已存事件(解码['meta'],list(解码['events']),{'kind':'jsonl','path':路径})
        return 解码

    def 持久化批次(自身,会话头:dict,事件列表:list,已物化:bool,继承事件数:int):
        '耐久追加一批；首次写入时惰性物化'
        if 已物化:
            自身.追加行(会话头,事件列表)
        else:
            自身.物化(会话头,继承事件数,事件列表)
            自身.写者登记.已物化(会话头['id'])

    def 经协调器追加(自身,句柄:jsonl会话句柄,批次:tuple|list):
        '写句柄要落盘时走这里：协调器是唯一游标主人，句柄只报物理事实'
        自身.协调器.追加经句柄(句柄.id,批次)
        句柄.状态.已物化=True#此后走追加而非物化
        句柄.状态.预热源=None#预热源用完即弃
        句柄.观察长度=自身.协调器.状态表[句柄.id].已落盘条数

    def 写恢复尾(自身,句柄:jsonl会话句柄,恢复尾:list):
        '打开时从撕裂帧恢复出的完整记录，也要经协调器记入游标'
        if len(恢复尾)==0:
            return
        自身.协调器.追加经句柄(句柄.id,恢复尾)

    def 持久化头(自身,会话头:dict,继承事件数:int):
        '为显式刷过的空会话物化仅头产物'
        自身.物化(会话头,继承事件数,[])
        自身.写者登记.已物化(会话头['id'])

    def 修复撕裂尾(自身,会话头:dict,撕裂标记:撕裂标记类型|None,关闭事件:list):
        '截断撕裂字节，再把已恢复与合成的关闭事件按序补写下去'
        if 撕裂标记 is not None:
            自身.截断撕裂尾(会话头,撕裂标记.截断到)
        待写=list(撕裂标记.已恢复 if 撕裂标记 is not None else [])+list(关闭事件)#恢复行在前
        if len(待写)>0:
            自身.追加行(会话头,待写)

    def 有挂起会话(自身,标识:str)->bool:
        '本进程是否仍跟踪已创建但未物化会话'
        return 自身.写者登记.有挂起(标识)

    def 释放句柄(自身,句柄:jsonl会话句柄,已物化:bool):
        '关闭时释放后端簿记'
        自身.写者登记.释放(句柄,已物化)

    def 取得写租约(自身,会话头:dict)->会话写租约:
        '为正在物化的会话取得跨进程写锁'
        目录=产物路径工具.会话目录(自身.根,会话头.get('cwd'),会话头['id'])
        return 会话写租约.取得(目录,会话头['id'])

    def 能力(自身)->dict:
        'JSONL 后端按会话目录整份删除，支持删除'
        return {'delete':True}

    def 预留删除(自身,标识:str,选项:dict|None=None)->jsonl删除预留:
        '占住跨进程写锁并交出可删除的预留。会话不存在时仍交出预留'
        自身.写者登记.声明写(标识)
        租约=None
        目录=None
        try:
            选中=自身.查找日志(标识,None if 选项 is None else 选项.get('signal'))
            if 选中 is not None:
                目录=os.path.dirname(选中.当代路径)
                租约=会话写租约.取得(目录,标识)
        except BaseException:
            自身.写者登记.释放声明(标识)
            raise
        return jsonl删除预留(自身,标识,租约,目录)

    def 加载已存日志(自身,标识:str,信号:object=None)->dict|None:
        '查找并解码；历史代明确拒绝'
        选中=自身.查找日志(标识,信号)
        if 选中 is None:
            return None
        if 选中.源版本<会话格式版本:
            raise 会话格式不支持错误(
                f'会话 {标识!r} 的存盘格式是 v{选中.源版本}，本构建只支持 v{会话格式版本}',
                {'kind':'jsonl','path':选中.源路径},
            )
        if 选中.源版本>会话格式版本:
            raise 会话格式不支持错误(
                f'会话 {标识!r} 的存盘格式是 v{选中.源版本}，本构建只支持 v{会话格式版本}',
                {'kind':'jsonl','path':选中.源路径},
            )
        稳定=代次文件工具.读取稳定文件(选中.源路径,信号)
        解码=自身.解码日志字节(稳定.字节,信号)
        解码['revision']=修订工具.会话持久化修订(稳定.身份.成串())
        解码['status']='current'
        return 解码

    def 要求已存日志(自身,标识:str,信号:object=None)->dict:
        '产物缺失时大声拒绝'
        已存=自身.加载已存日志(标识,信号)
        if 已存 is None:
            raise 会话持久化未找到错误(标识)
        return 已存

    def 定位(自身,会话头:dict)->dict:
        '返回此后端为该会话保存日志的本地目标路径，不要求已经物化'
        return {'kind':'jsonl','path':产物路径工具.日志路径(自身.根,会话头,自身.压缩)}

    def 检查(自身,标识:str,信号:object=None)->dict:
        '遗留入口，转给协调器做不发布的检查'
        return 自身.协调器.检查(标识,信号)


jsonl会话持久化.依赖=['sessions']
jsonl会话持久化.name='session-persistence-jsonl'
jsonl会话持久化.Config=jsonl持久化配置
default=jsonl会话持久化
