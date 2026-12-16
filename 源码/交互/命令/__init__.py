'人类命令注册表。普通上下文上的定义是全局的，智能体上下文里的定义只遮住该智能体'
import re
import uuid
from dataclasses import dataclass as 数据类
from operator import itemgetter as 取项
from ...内核.作用域 import 具名条目,作用域层集
from ...依赖.cordis import 服务
from ...附件.附件 import 准入编码图像批次
from ...附件.附件 import 附件错误,附件不存在
from .标识构造 import 命令定义标识,命令标识
from .异常 import 命令错误

命令名形态=re.compile(r'^[a-z][a-z0-9_-]*\Z',re.ASCII)
斜杠命令形态=re.compile(r'^/([a-z][a-z0-9_-]*)(?=\Z|[\t\n\r ])',re.ASCII)
来源序号上限=9007199254740991#会话日志 JSON 数字的精度上界
空附件=()

@数据类(frozen=True)
class 斜杠命令:
    '一行斜杠命令拆开的名字和逐字尾部'
    命令名:str
    原文:str

def 解析命令(行):
    '拆出斜杠命令名和逐字尾部。整行不是命令时为 None'
    匹配=斜杠命令形态.match(行)
    if 匹配 is None:
        return None
    return 斜杠命令(匹配.group(1),行[匹配.end(0):])

def 渲染抛出(抛出值):
    '把抛出值收成文本。字符串化自己再抛时不再往下追'
    try:
        return str(抛出值)
    except Exception:
        return '<unrenderable thrown value>'

_未写=object()#可选键没写时的标记，成字典时不带这个键

@数据类(frozen=True)
class 命令输入:
    '登记收下的输入提示。附件旗没写时不进字典'
    提示:str
    附件:object=_未写

    def 成字典(自身):
        '界面仍按 hint、attachments 读'
        结果={'hint':自身.提示}
        if 自身.附件 is not _未写:
            结果['attachments']=自身.附件
        return 结果

@数据类(frozen=True)
class 命令定义记录:
    '层里的定义。可选键没写时不进字典'
    名称:str
    说明:str
    处理:object
    定义标识:object=_未写
    输入:object=_未写
    记录输入:object=_未写

    def 成字典(自身):
        '查找交回调用方时仍是 name、description、handler 这些原键'
        结果={'name':自身.名称,'description':自身.说明,'handler':自身.处理}
        if 自身.定义标识 is not _未写:
            结果['definitionId']=自身.定义标识
        if 自身.输入 is not _未写:
            结果['input']=自身.输入.成字典()
        if 自身.记录输入 is not _未写:
            结果['recordInput']=自身.记录输入
        return 结果

@数据类(frozen=True)
class 命令描述记录:
    '给界面的描述。可选键没写时不进字典'
    名称:str
    说明:str
    定义标识:object=_未写
    输入:object=_未写

    def 成字典(自身):
        '列出交回界面时仍是 name、description、definitionId、input'
        结果={'name':自身.名称,'description':自身.说明}
        if 自身.定义标识 is not _未写:
            结果['definitionId']=自身.定义标识
        if 自身.输入 is not _未写:
            结果['input']=自身.输入.成字典()
        return 结果

@数据类(frozen=True)
class 归一命令:
    '一次登记收进层里的定义和描述'
    定义:命令定义记录
    描述:命令描述记录

def 归一化定义(定义):
    '登记前拒掉非法命令。返回内部定义和给界面的描述'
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
    输入=_未写
    if 'input' in 定义:
        原始输入=定义['input']
        提示=原始输入['hint'] if isinstance(原始输入,dict) and 'hint' in 原始输入 else None
        if not isinstance(提示,str):
            raise TypeError(f'命令 "{名}" 的 input hint 必须是字符串')
        if len(提示.strip())==0:
            raise TypeError(f'命令 "{名}" 的 input hint 不得为空')
        附件=_未写
        if isinstance(原始输入,dict) and 'attachments' in 原始输入 and 原始输入['attachments'] is not None:
            附件旗=原始输入['attachments']
            if not isinstance(附件旗,bool):
                raise TypeError(f'命令 "{名}" 的 input attachments 标志必须是布尔值')
            if 附件旗 is True:
                附件=True
        输入=命令输入(提示,附件)
    定义标识=定义['definitionId'] if 'definitionId' in 定义 else _未写
    记录输入=定义['recordInput'] if 'recordInput' in 定义 else _未写
    定义记录=命令定义记录(名,摘要,处理,定义标识,输入,记录输入)
    描述记录=命令描述记录(名,摘要,定义标识,输入)
    return 归一命令(定义记录,描述记录)

def 归一化结果(命令,值):
    '处理函数的返回值只留下成功或失败。非法结果写成命令错误文本前会先被拒绝'
    if not isinstance(值,dict) or 'kind' not in 值:
        raise TypeError(f'命令 "{命令}" 的 handler 必须返回 CommandResult')
    种类=值['kind']
    if 种类=='success':
        结果={'kind':'success'}
        if 'text' in 值:
            文本=值['text']
            if not isinstance(文本,str):
                raise TypeError(f'命令 "{命令}" 的成功文本在给出时必须是字符串')
            结果['text']=文本
        if 'sourceEventSeq' in 值:
            序号=值['sourceEventSeq']
            if isinstance(序号,bool) or not isinstance(序号,int) or 序号<0 or 序号>来源序号上限:
                raise TypeError(f'命令 "{命令}" 的成功 sourceEventSeq 在给出时必须是非负安全整数')
            结果['sourceEventSeq']=序号
        return 结果
    if 种类=='error':
        文本=值['text'] if 'text' in 值 else None
        if not isinstance(文本,str) or len(文本.strip())==0:
            raise TypeError(f'命令 "{命令}" 的错误文本必须是非空字符串')
        return {'kind':'error','text':文本}
    raise TypeError(f'命令 "{命令}" 返回了未知结果种类 "{种类}"')

def 准入命令附件(存储,附件列表,解析文件回执):
    '按提交顺序把图片和文件回执收成附件块'
    #文件回执去重解析，不认识的凭证失败
    文件表={}
    for 附件 in 附件列表:
        if 附件['type']!='file':
            continue
        回执=附件['receiptId']
        if 回执 in 文件表:
            continue
        文件=解析文件回执(回执)
        if 文件 is None:
            raise 附件不存在('本会话不认识这个上传凭证')
        文件表[回执]=文件
    #图片整批准入后，再按提交顺序交回块
    图像列表=[]
    for 附件 in 附件列表:
        if 附件['type']!='image':
            continue
        图片={'mediaType':附件['mediaType'],'data':附件['data']}
        if 'name' in 附件:
            图片['name']=附件['name']
        图像列表.append(图片)
    图像引用=准入编码图像批次(存储,图像列表) if len(图像列表)>0 else []
    图像游标=0
    块列表=[]
    for 附件 in 附件列表:
        if 附件['type']=='image':
            块列表.append({'type':'image','attachment':图像引用[图像游标].组字典()})
            图像游标+=1
            continue
        块列表.append({'type':'file','attachment':文件表[附件['receiptId']]})
    return 块列表

def 获取层命令(命令层对象):
    '合并各层时取出这一层的具名登记'
    return 命令层对象.命令

class 命令层:
    '全局层或某一个作用域层上的命令'
    def __init__(自身,作用域):
        '作用域为 None 时是全局层，重复登记的报错文案因此不同'
        def 重复错误(名):
            if 作用域 is None:
                return 命令错误(f'命令 "{名}" 已经注册（若要按智能体区分，把注入命令的插件挂到该智能体的 `agent.ctx` 下）')
            return 命令错误(f'命令 "{名}" 已在此作用域注册')
        自身.命令=具名条目(重复错误)

    def __bool__(自身):
        '这一层还有没有命令。层集用它决定要不要丢掉空层'
        return bool(自身.命令)

class 命令插件(服务):
    '同名时该智能体的定义盖住全局'
    可选依赖=['attachments']#无附件存储时带附件的命令回错误
    def __init__(自身,上下文):
        '以 commands 名安装'
        super().__init__(上下文,'commands')
        def 建层(作用域):
            return 命令层(作用域)
        def 层变():
            自身.ctx.广播('commands/change')
        自身.层集=作用域层集(建层,层变)
        自身.命令序号=0
        自身.实例令牌=uuid.uuid4().hex[:8]
        自身.文件回执解析器=None

    def 登记(自身,定义):
        '登记一条全局或当前智能体作用域的命令，返回拆除器'
        登记过的定义=归一化定义(定义)
        def 插入(层):
            return 层.命令.插入(登记过的定义.定义.名称,登记过的定义)
        return 自身.层集.副作用(自身.ctx,插入,{'标签':'commands.register()'})

    def 登记文件回执解析器(自身,解析器):
        '登记本会话文件回执的唯一解析器，返回只拆掉这一次的拆除器'
        if 自身.文件回执解析器 is not None:
            raise 命令错误('commands: 文件凭证解析器只能登记一次')
        自身.文件回执解析器=解析器
        def 拆除():
            if 自身.文件回执解析器 is 解析器:
                自身.文件回执解析器=None
        return 拆除

    def 列出(自身,智能体):
        '该智能体看得到的命令描述，按名字排序'
        列表=[视图项.描述.成字典() for 视图项 in 自身.视图(智能体).values()]
        列表.sort(key=取项('name'))
        return 列表

    def 查找(自身,智能体,名):
        '按名字取生效定义。没有则是 None'
        视图=自身.视图(智能体)
        if 名 not in 视图:
            return None
        return 视图[名].定义.成字典()

    def 执行(自身,智能体,行,提交附件,信号):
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
        if 定义.记录输入 is _未写 or 定义.记录输入 is not False:
            运行载荷['args']=解析出的命令.原文
        会话=智能体.session
        会话.追加('command/run',运行载荷)
        def 结算(结果):
            完成载荷={'commandId':配对标识,'kind':结果['kind']}
            if 'text' in 结果:
                完成载荷['text']=结果['text']
            if 结果['kind']=='success' and 'sourceEventSeq' in 结果:
                完成载荷['sourceEventSeq']=结果['sourceEventSeq']
            会话.追加('command/done',完成载荷)
            return {'commandId':配对标识,'result':结果}
        #声明了附件才准入，失败写成错误结果
        附件块=空附件
        if len(提交附件)>0:
            输入=None if 定义.输入 is _未写 else 定义.输入
            if 输入 is None or 输入.附件 is _未写 or 输入.附件 is not True:
                return 结算({'kind':'error','text':f'/{解析出的命令.命令名} 不接受附件'})
            存储=自身.ctx.获取服务('attachments',False)
            if 存储 is None:
                return 结算({'kind':'error','text':f'/{解析出的命令.命令名}：附件不可用，因为没有组合附件存储'})
            try:
                def 解析回执(回执标识):
                    if 自身.文件回执解析器 is None:
                        return None
                    return 自身.文件回执解析器(智能体,回执标识)
                附件块=准入命令附件(存储,提交附件,解析回执)
            except 附件错误 as 错误:
                return 结算({'kind':'error','text':str(错误)})
            except Exception as 错误:
                自身.失败结算(会话,解析出的命令.命令名,配对标识,错误)
                raise
        #处理函数的返回归一后写 command/done
        调用={'commandId':配对标识,'agent':智能体,'rawInput':解析出的命令.原文,'attachments':附件块}
        try:
            输出=定义.处理(调用)
            结果=归一化结果(解析出的命令.命令名,输出)
        except Exception as 错误:
            自身.失败结算(会话,解析出的命令.命令名,配对标识,错误)
            raise
        return 结算(结果)

    def 失败结算(自身,会话,命令,配对标识,错误):
        '失败路径补写 command/done。补写再失败只记警告，原来的异常继续往外抛'
        if isinstance(错误,Exception) and len(错误.args)>0 and isinstance(错误.args[0],str):
            失败文本=错误.args[0]
        else:
            失败文本=渲染抛出(错误)
        try:
            会话.追加('command/done',{'commandId':配对标识,'kind':'error','text':失败文本})
        except Exception as 追加错误:
            自身.ctx.日志.警告(f'命令 "{命令}"：追加 command/done 失败：{渲染抛出(追加错误)}')

    def 铸造命令标识(自身):
        '本实例内单调的配对 id'
        自身.命令序号+=1
        return 命令标识(f'cmd-{自身.实例令牌}-{自身.命令序号}')

    def 视图(自身,智能体):
        '全局定义再叠该智能体的作用域，同名时作用域胜出'
        return 自身.层集.合并(智能体,获取层命令)

__all__=[
    '命令名形态','斜杠命令形态','解析命令',
    '命令错误','命令层','命令插件','命令定义标识','命令标识',
]
default=命令插件
