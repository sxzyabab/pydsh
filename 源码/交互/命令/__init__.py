'人类命令注册表。普通上下文上的定义是全局的，智能体上下文里的定义只遮住该智能体'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import re
import uuid
from dataclasses import dataclass as 数据类
from operator import attrgetter as 取属性,itemgetter as 取项
from ...内核.作用域 import 具名条目,作用域层集
from ...依赖.cordis import 服务
from ...附件.附件 import 准入编码图像批次
from ...附件.附件 import 附件错误,附件不存在
from . import (
    异常,
    标识构造,
)
from .标识构造 import 命令定义标识,命令标识
from .异常 import 命令错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话

命令名形态=re.compile(r'^[a-z][a-z0-9_-]*\Z',re.ASCII)
斜杠命令形态=re.compile(r'^/([a-z][a-z0-9_-]*)(?=\Z|[\t\n\r ])',re.ASCII)

################################ 解析结果 ################################

@数据类(frozen=True)
class 斜杠命令:
    '一行斜杠命令拆开的名字和逐字尾部'
    命令名:str
    原文:str

def 解析命令(行:str)->斜杠命令|None:
    '拆出斜杠命令名和逐字尾部。整行不是命令时为 None'
    匹配=斜杠命令形态.match(行)
    if 匹配 is None:
        return None
    return 斜杠命令(匹配.group(1),行[匹配.end(0):])

################################ 登记项 ################################

@数据类(frozen=True)
class 命令输入:
    '登记收下的输入提示。允许附件时界面才给这条命令挂附件'
    提示:str
    允许附件:bool=False

    @classmethod
    def 从原始(类,值:object)->命令输入:
        '校验调用方交来的 input 对象。写了附件旗就必须是布尔'
        if not isinstance(值,dict):
            raise TypeError('命令的 input hint 必须是字符串')
        提示=值['hint'] if 'hint' in 值 else None
        if not isinstance(提示,str):
            raise TypeError('命令的 input hint 必须是字符串')
        if len(提示.strip())==0:
            raise TypeError('命令的 input hint 不得为空')
        附件旗=值['attachments'] if 'attachments' in 值 else None
        if 附件旗 is not None and not isinstance(附件旗,bool):
            raise TypeError('命令的 input attachments 标志必须是布尔值')
        return 类(提示,附件旗 is True)

    def 转字典(自身)->dict:
        '界面按 hint、attachments 读。不接受附件时不写这个键'
        结果={'hint':自身.提示}
        if 自身.允许附件:
            结果['attachments']=True
        return 结果

@数据类(frozen=True)
class 命令定义记录:
    '层里的定义。带处理函数，因此按对象交给调用方，不转线协议形状'
    名称:str
    说明:str
    处理:object
    定义标识:str|None=None
    输入:命令输入|None=None
    记录输入:bool=True

    def 接受附件(自身)->bool:
        '只有声明过输入且允许附件时才收附件'
        return 自身.输入 is not None and 自身.输入.允许附件

@数据类(frozen=True)
class 命令描述记录:
    '给界面的描述。线路值是 name、description、definitionId、input'
    名称:str
    说明:str
    定义标识:str|None=None
    输入:命令输入|None=None

    def 转字典(自身)->dict:
        '浏览器边界：没有的定义标识与输入不写'
        结果={'name':自身.名称,'description':自身.说明}
        if 自身.定义标识 is not None:
            结果['definitionId']=自身.定义标识
        if 自身.输入 is not None:
            结果['input']=自身.输入.转字典()
        return 结果

@数据类(frozen=True)
class 已登记命令:
    '一次登记收进层里的定义和描述'
    定义:命令定义记录
    描述:命令描述记录

    @classmethod
    def 从原始(类,定义:object)->已登记命令:
        '登记前拒掉非法命令，拆出内部定义与给界面的描述'
        #名字、说明或处理函数非法就拒绝登记
        名=定义['name'] if 'name' in 定义 else None
        if 名 is None or 命令名形态.fullmatch(名) is None:
            raise TypeError(f'命令名 "{名}" 必须匹配 {命令名形态.pattern}')
        摘要=定义['description'] if 'description' in 定义 else None
        if not isinstance(摘要,str):
            raise TypeError(f'命令 "{名}" 的 description 必须是字符串')
        if len(摘要.strip())==0:
            raise TypeError(f'命令 "{名}" 的 description 不得为空')
        处理=定义['handler'] if 'handler' in 定义 else None
        if not callable(处理):
            raise TypeError(f'命令 "{名}" 的 handler 必须是函数')
        #有 input 时提示不能空，附件旗必须是布尔
        输入=None
        if 'input' in 定义:
            输入=命令输入.从原始(定义['input'])
        定义标识=定义['definitionId'] if 'definitionId' in 定义 else None
        记录输入=True
        if 'recordInput' in 定义:
            记录输入=定义['recordInput'] is not False
        定义记录=命令定义记录(名,摘要,处理,定义标识,输入,记录输入)
        描述记录=命令描述记录(名,摘要,定义标识,输入)
        return 类(定义记录,描述记录)

################################ 命令结局 ################################

@数据类(frozen=True)
class 命令成功结果:
    '成功结局。源事件序号指向更早的权威领域事件'
    文本:str|None=None
    源事件序号:int|None=None
    种类:str='success'

    def 转字典(自身)->dict:
        '远程响应与 command/done 共用这个线协议形状'
        结果={'kind':'success'}
        if 自身.文本 is not None:
            结果['text']=自身.文本
        if 自身.源事件序号 is not None:
            结果['sourceEventSeq']=自身.源事件序号
        return 结果

    def 成完成载荷(自身,配对标识:str)->dict:
        'command/done 的完整载荷'
        return {'commandId':配对标识,**自身.转字典()}

@数据类(frozen=True)
class 命令失败结果:
    '失败结局。文本非空'
    文本:str
    种类:str='error'

    def 转字典(自身)->dict:
        '失败只有种类与文本'
        return {'kind':'error','text':自身.文本}

    def 成完成载荷(自身,配对标识:str)->dict:
        'command/done 的完整载荷'
        return {'commandId':配对标识,**自身.转字典()}

@数据类(frozen=True)
class 命令调用:
    '交给处理函数的一次调用。进程内按字段读，不按线路键'
    配对标识:str
    智能体:object
    原文:str
    附件:tuple

@数据类(frozen=True)
class 命令执行回执:
    '一次执行交给调用方的配对标识与结局'
    配对标识:str
    结果:object

    def 转字典(自身)->dict:
        '远程响应的线协议形状'
        return {'commandId':自身.配对标识,'result':自身.结果.转字典()}

class 命令结果工具:
    '把处理函数的返回值校验成命令结局，并把抛出值收成失败文本'
    @staticmethod
    def 从原始(命令:str,值:object)->命令成功结果|命令失败结果:
        '只留下成功或失败。非法结果按命令名报给调用方'
        if type(值) is 命令成功结果:
            if 值.文本 is not None and not isinstance(值.文本,str):
                raise TypeError(f'命令 "{命令}" 的成功文本在给出时必须是字符串')
            序号=值.源事件序号
            序号非法=isinstance(序号,bool) or not isinstance(序号,int) or 序号<0
            if 序号 is not None and 序号非法:
                raise TypeError(
                    f'命令 "{命令}" 的成功 sourceEventSeq 在给出时必须是非负整数')
            return 值
        if type(值) is 命令失败结果:
            if not isinstance(值.文本,str) or len(值.文本.strip())==0:
                raise TypeError(f'命令 "{命令}" 的错误文本必须是非空字符串')
            return 值
        raise TypeError(f'命令 "{命令}" 的 handler 必须返回命令成功结果或命令失败结果')

    @classmethod
    def 从错误(类,错误:object)->命令失败结果:
        '失败结局：异常带字符串首参时用它，否则字符串化抛出值'
        首参可用=isinstance(错误,Exception) and len(错误.args)>0
        if 首参可用 and isinstance(错误.args[0],str):
            return 命令失败结果(错误.args[0])
        return 命令失败结果(类.渲染抛出(错误))

    @staticmethod
    def 渲染抛出(抛出值:object)->str:
        '把抛出值收成文本。字符串化自己再抛时不再往下追'
        try:
            return str(抛出值)
        except Exception:
            return '无法渲染的抛出值'

################################ 注册表 ################################

class 命令层:
    '全局层或某一个作用域层上的命令'
    def __init__(自身,作用域:object):
        '作用域为 None 时是全局层，重复登记的报错文案因此不同'
        def 重复错误(名:str)->命令错误:
            if 作用域 is None:
                return 命令错误(
                    f'命令 "{名}" 已经注册'
                    '（若要按智能体区分，把注入命令的插件挂到该智能体的 `agent.ctx` 下）')
            return 命令错误(f'命令 "{名}" 已在此作用域注册')
        自身.命令=具名条目(重复错误)

    def __bool__(自身)->bool:
        '这一层还有没有命令。层集用它决定要不要丢掉空层'
        return bool(自身.命令)

class 命令插件(服务):
    '同名时该智能体的定义盖住全局'
    可选依赖=['attachments']#无附件存储时带附件的命令回错误

    def __init__(自身,上下文:上下文):
        '以 commands 名安装'
        super().__init__(上下文,'commands')
        自身.层集=作用域层集(命令层,自身.广播命令变更)
        自身.命令序号=0
        自身.实例令牌=uuid.uuid4().hex[:8]
        自身.文件回执解析器=None

    def 广播命令变更(自身):
        '登记表变了就通知界面重拉目录'
        自身.ctx.广播('commands/change')

    def 登记(自身,定义:dict)->object:
        '登记一条全局或当前智能体作用域的命令，返回拆除器'
        登记项=已登记命令.从原始(定义)
        def 插入(层:命令层)->object:
            return 层.命令.插入(登记项.定义.名称,登记项)
        return 自身.层集.副作用(自身.ctx,插入,{'标签':'commands.register()'})

    def 登记文件回执解析器(自身,解析器:可调用)->可调用:
        '登记本会话文件回执的唯一解析器，返回只拆掉这一次的拆除器'
        if 自身.文件回执解析器 is not None:
            raise 命令错误('commands: 文件凭证解析器只能登记一次')
        自身.文件回执解析器=解析器
        def 拆除():
            if 自身.文件回执解析器 is 解析器:
                自身.文件回执解析器=None
        return 拆除

    def 列出(自身,智能体:object)->tuple:
        '该智能体看得到的命令描述，按名字排序'
        列表=[视图项.描述 for 视图项 in 自身.视图(智能体).values()]
        列表.sort(key=取属性('名称'))
        return tuple(列表)

    def 查找(自身,智能体:object,名:str)->命令定义记录|None:
        '按名字取生效定义。没有则是 None'
        视图=自身.视图(智能体)
        if 名 not in 视图:
            return None
        return 视图[名].定义

    def 执行(自身,智能体:object,行:str,提交附件:list,信号:object)->命令执行回执|None:
        '执行一条已知斜杠命令，不把命令行发给模型。处理函数同步返回'
        #认不出或没有该命令时不写日志
        解析出的命令=解析命令(行)
        if 解析出的命令 is None:
            return None
        视图=自身.视图(智能体)
        if 解析出的命令.命令名 not in 视图:
            return None
        命令=视图[解析出的命令.命令名]
        配对标识=自身.铸造命令标识()
        定义=命令.定义
        运行载荷={'commandId':配对标识,'name':解析出的命令.命令名,'source':{'kind':'user'}}
        if 定义.记录输入:
            运行载荷['args']=解析出的命令.原文
        会话=智能体.session
        会话.追加('command/run',运行载荷)
        def 结算(结果:命令成功结果|命令失败结果)->命令执行回执:
            '写 command/done 并交出远程响应'
            会话.追加('command/done',结果.成完成载荷(配对标识))
            return 命令执行回执(配对标识,结果)
        #声明了附件才准入，失败写成错误结果
        附件块=()
        if len(提交附件)>0:
            if not 定义.接受附件():
                return 结算(命令失败结果(f'/{解析出的命令.命令名} 不接受附件'))
            存储=自身.ctx.获取服务('attachments',False)
            if 存储 is None:
                return 结算(命令失败结果(f'/{解析出的命令.命令名}：附件不可用，因为没有组合附件存储'))
            try:
                附件块=自身.准入附件(智能体,存储,提交附件)
            except 附件错误 as 错误:
                return 结算(命令失败结果(str(错误)))
            except Exception as 错误:
                自身.失败结算(会话,解析出的命令.命令名,配对标识,错误)
                raise
        #处理函数的返回归一后写 command/done。信号只是远程调用的第四段，本仓不设中止通道
        调用=命令调用(配对标识,智能体,解析出的命令.原文,tuple(附件块))
        try:
            输出=定义.处理(调用)
            结果=命令结果工具.从原始(解析出的命令.命令名,输出)
        except Exception as 错误:
            自身.失败结算(会话,解析出的命令.命令名,配对标识,错误)
            raise
        return 结算(结果)

    def 失败结算(自身,会话:会话,命令:str,配对标识:str,错误:object):
        '失败路径补写 command/done。补写再失败只记警告，原来的异常继续往外抛'
        失败结果=命令结果工具.从错误(错误)
        try:
            会话.追加('command/done',失败结果.成完成载荷(配对标识))
        except Exception as 追加错误:
            警告文本=命令结果工具.渲染抛出(追加错误)
            自身.ctx.日志.警告(f'命令 "{命令}"：追加 command/done 失败：{警告文本}')

    def 准入附件(自身,智能体:object,存储:object,提交附件:list)->list:
        '按提交顺序把图片和文件回执收成附件块'
        def 解析回执(回执标识:object)->object:
            '本会话的文件回执解析器；没有登记时视为不认识'
            if 自身.文件回执解析器 is None:
                return None
            return 自身.文件回执解析器(智能体,回执标识)
        #文件回执去重解析，不认识的凭证失败
        文件表={}
        for 附件 in 提交附件:
            if 附件['type']!='file':
                continue
            回执=附件['receiptId']
            if 回执 in 文件表:
                continue
            文件=解析回执(回执)
            if 文件 is None:
                raise 附件不存在('本会话不认识这个上传凭证')
            文件表[回执]=文件
        #图片整批准入后，再按提交顺序交回块
        图像列表=[]
        for 附件 in 提交附件:
            if 附件['type']!='image':
                continue
            图片={'mediaType':附件['mediaType'],'data':附件['data']}
            if 'name' in 附件:
                图片['name']=附件['name']
            图像列表.append(图片)
        图像引用=准入编码图像批次(存储,图像列表) if len(图像列表)>0 else []
        图像游标=0
        块列表=[]
        for 附件 in 提交附件:
            if 附件['type']=='image':
                块列表.append({'type':'image','attachment':图像引用[图像游标].组字典()})
                图像游标+=1
                continue
            块列表.append({'type':'file','attachment':文件表[附件['receiptId']]})
        return 块列表

    def 铸造命令标识(自身)->str:
        '本实例内单调的配对 id'
        自身.命令序号+=1
        return 命令标识(f'cmd-{自身.实例令牌}-{自身.命令序号}')

    def 视图(自身,智能体:object)->dict:
        '全局定义再叠该智能体的作用域，同名时作用域胜出'
        return 自身.层集.合并(智能体,取属性('命令'))

__all__=[
    '命令名形态','斜杠命令形态','解析命令',
    '命令错误','命令层','命令插件','命令定义标识','命令标识',
    '命令描述记录','命令调用','命令执行回执',
    '命令成功结果','命令失败结果',
]
default=命令插件