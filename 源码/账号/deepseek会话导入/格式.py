'校验 DeepSeek 导出 JSON。只查导入会读的字段，不认识的片段类型放行'
from __future__ import annotations
lazy import json,re
lazy from dataclasses import dataclass as 数据类
lazy from datetime import datetime,timezone
lazy from .异常 import 导出来源错误,导出对话错误
__all__=[
    '导出格式工具','支持的导出格式版本','索引不可读','片段类型表',
    '检索结果','链接结果','导出文件','请求片段','回复片段','模板片段',
    '思考片段','搜索片段','打开片段','链接片段','文件片段','导出消息',
    '对话文件','索引行',
]

支持的导出格式版本=3#本导入器只读这一版 manifest
索引不可读='压缩包里没有可读的 chat_session_index.json'#四个分支都归到这一句

#re.ASCII：导出里的时间只可能是 ASCII 数字，不加这一条 \d 会吃全角与其他 Unicode 数字
时间模式=re.compile(
    r'^([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]+))?(Z|[+-][0-9]{2}:[0-9]{2})\Z',
    re.ASCII,
)
纪元=datetime(1970,1,1,tzinfo=timezone.utc)


class 导出格式工具:
    '导出 JSON 的字段读取、片段解析与整包校验。字段读取只在这一类里'

    @staticmethod
    def 解析导出时间(文本:object)->int|None:
        '解析导出时间。只接受 0、3、6、9 位小数的 RFC3339，非法时没有结果'
        if not isinstance(文本,str):
            return None
        匹配=时间模式.fullmatch(文本)
        if 匹配 is None:
            return None
        小数=匹配.group(2) or ''
        if len(小数) not in (0,3,6,9):
            return None
        时区=匹配.group(3)
        if 时区=='Z':
            时区='+00:00'
        毫秒位=(小数+'000')[:3]
        try:
            时刻=datetime.fromisoformat(匹配.group(1)+'.'+毫秒位+时区)
        except ValueError:
            return None
        毫秒=int((时刻.astimezone(timezone.utc)-纪元).total_seconds()*1000)
        if 毫秒<0:
            return None
        return 毫秒

    @staticmethod
    def 解析JSON(字节:bytes)->object|None:
        '把一条 JSON 文件解出来。不是合法 UTF-8 JSON 时没有结果'
        try:
            return json.loads(字节.decode('utf-8'))
        except (UnicodeDecodeError,json.JSONDecodeError):
            return None

    @staticmethod
    def 读取对象(候选值:object,说明:str)->dict:
        '不是对象就拒绝'
        if not isinstance(候选值,dict):
            raise ValueError(说明)
        return 候选值

    @staticmethod
    def 读取数组(记录:dict,键名:str)->list:
        '键必须存在且是数组。导出里数组字段从不省略，省略说明写坏了'
        if 键名 not in 记录 or not isinstance(记录[键名],list):
            raise ValueError(键名+' 必须是数组')
        return 记录[键名]

    @staticmethod
    def 读取必填字符串(记录:dict,键名:str)->str:
        '键必须是字符串，且不能是空串'
        if 键名 not in 记录 or not isinstance(记录[键名],str) or 记录[键名]=='':
            raise ValueError(键名+' 必须是非空字符串')
        return 记录[键名]

    @staticmethod
    def 读取文本(记录:dict,键名:str)->str|None:
        '缺席、空或字符串都收。别的类型拒绝'
        if 键名 not in 记录 or 记录[键名] is None:
            return None
        if not isinstance(记录[键名],str):
            raise ValueError(键名+' 必须是字符串或空')
        return 记录[键名]

    @staticmethod
    def 读取非负整数(记录:dict,键名:str,缺省:int|None=None)->int|None:
        '缺席或空时给缺省；给了就必须是非负整数。布尔是 int 的子类，必须排掉'
        if 键名 not in 记录 or 记录[键名] is None:
            return 缺省
        字段值=记录[键名]
        if isinstance(字段值,bool) or not isinstance(字段值,int) or 字段值<0:
            raise ValueError(键名+' 必须是非负整数或空')
        return 字段值

    @staticmethod
    def 读取非负数字(记录:dict,键名:str)->float|None:
        '缺席或空时没有结果；给了就必须是非负数字'
        if 键名 not in 记录 or 记录[键名] is None:
            return None
        字段值=记录[键名]
        if isinstance(字段值,bool) or not isinstance(字段值,(int,float)) or 字段值<0:
            raise ValueError(键名+' 必须是非负数字或空')
        return 字段值

    @staticmethod
    def 读取布尔(记录:dict,键名:str)->bool:
        '键必须存在且是布尔。导出里这个字段从不省略'
        if 键名 not in 记录 or not isinstance(记录[键名],bool):
            raise ValueError(键名+' 必须是布尔值')
        return 记录[键名]

    @staticmethod
    def 校验清单(字节:bytes):
        '读 manifest.json。版本不是本导入器认识的那一版就拒绝整包'
        数据=导出格式工具.解析JSON(字节)
        版本=数据.get('export_format_version') if isinstance(数据,dict) else None
        版本合法=isinstance(版本,(int,float)) and not isinstance(版本,bool)
        if 版本合法 is not True or 版本!=支持的导出格式版本:
            raise 导出来源错误(
                'unsupported-version',
                f'manifest.json 必须声明 export_format_version {支持的导出格式版本}',
            )

    @staticmethod
    def 解析索引(字节:bytes)->list:
        '按最近更新给对话排位。读不出索引或一条都没有就拒绝整包'
        数据=导出格式工具.解析JSON(字节)
        #索引是选对话的唯一依据，半份索引会导错对话，所以任一行不合格都整包拒绝
        行表={}
        if isinstance(数据,list):
            for 索引记录 in 数据:
                try:
                    记录=索引行.从原始(索引记录)
                except ValueError as 错误:
                    raise 导出来源错误('missing-index',索引不可读) from 错误
                #同一标识重复出现只取第一次，导出把置顶项写了两遍
                if 记录.标识 in 行表:
                    continue
                行表[记录.标识]=记录
        else:
            raise 导出来源错误('missing-index',索引不可读)
        if len(行表)==0:
            raise 导出来源错误('no-conversations','导出里没有可以导入的对话')
        结果=list(行表.values())
        结果.sort(key=索引行.名次键)
        return 结果

    @staticmethod
    def 解析对话文件(字节:bytes)->对话文件:
        '解并校验一份对话文件'
        数据=导出格式工具.解析JSON(字节)
        if 数据 is None:
            raise 导出对话错误('对话文件不是合法 JSON')
        try:
            return 对话文件.从原始(数据)
        except ValueError as 错误:
            raise 导出对话错误(f'对话文件无效：{错误}') from 错误

    @staticmethod
    def 解析已知片段(信封:dict)->object|None:
        '校验导入会映射的片段。不认识的类型没有结果'
        类型=信封['type'] if 'type' in 信封 and isinstance(信封['type'],str) else None
        if 类型 is None:
            raise 导出对话错误('片段缺少 type')
        片段类=片段类型表.get(类型)
        if 片段类 is None:
            return None
        try:
            return 片段类.从原始(信封)
        except ValueError as 错误:
            raise 导出对话错误(f'片段 {类型} 字段无效：{错误}') from 错误


################################ 网页与文件结果 ################################

@数据类(frozen=True)
class 检索结果:
    '一条网页搜索结果。标题、摘要、发布于都可以空'
    网址:str
    标题:str|None
    摘要:str|None
    发布于:str|None

    @staticmethod
    def 从原始(数据:object)->检索结果:
        '一条搜索结果。网址必填，其余三项可空'
        记录=导出格式工具.读取对象(数据,'搜索结果必须是对象')
        return 检索结果(
            导出格式工具.读取必填字符串(记录,'url'),
            导出格式工具.读取文本(记录,'title'),
            导出格式工具.读取文本(记录,'snippet'),
            导出格式工具.读取文本(记录,'published_at'),
        )


@数据类(frozen=True)
class 链接结果:
    '一条 READ_LINK 结果。网址和标题都可以空'
    网址:str|None
    标题:str|None

    @staticmethod
    def 从原始(数据:object)->链接结果:
        '一条链接结果。网址与标题都可以空，两项都空的那条在转换时被丢掉'
        记录=导出格式工具.读取对象(数据,'链接结果必须是对象')
        return 链接结果(
            导出格式工具.读取文本(记录,'url'),
            导出格式工具.读取文本(记录,'title'),
        )


@数据类(frozen=True)
class 导出文件:
    'FILE 片段里的一个文件。导出路径为空表示压缩包里没有对应字节'
    标识:str
    文件名:str
    字节数:int
    是图片:bool
    导出路径:str|None

    @staticmethod
    def 从原始(数据:object)->导出文件:
        '一个文件条目。字节数缺席按 0：没有这个字段只影响合成文件卡上显示的大小'
        记录=导出格式工具.读取对象(数据,'文件条目必须是对象')
        return 导出文件(
            导出格式工具.读取必填字符串(记录,'id'),
            导出格式工具.读取必填字符串(记录,'file_name'),
            导出格式工具.读取非负整数(记录,'file_size',0),
            导出格式工具.读取布尔(记录,'is_image'),
            导出格式工具.读取文本(记录,'export_path'),
        )


################################ 片段 ################################
#每个类只认自己的 从原始。判别联合按种类分语义，所以同形状的片段也各是一个类

@数据类(frozen=True)
class 请求片段:
    '用户这一问的正文'
    内容:str

    @staticmethod
    def 从原始(信封:dict)->请求片段:
        '读取请求片段的正文'
        return 请求片段(导出格式工具.读取必填字符串(信封,'content'))


@数据类(frozen=True)
class 回复片段:
    '助手这一答的正文'
    内容:str

    @staticmethod
    def 从原始(信封:dict)->回复片段:
        '读取回复片段的正文'
        return 回复片段(导出格式工具.读取必填字符串(信封,'content'))


@数据类(frozen=True)
class 模板片段:
    '服务端模板回复，出现即代表这一答不是模型生成'
    内容:str

    @staticmethod
    def 从原始(信封:dict)->模板片段:
        '读取模板片段的正文'
        return 模板片段(导出格式工具.读取必填字符串(信封,'content'))


@数据类(frozen=True)
class 思考片段:
    '一段思考。耗时秒可以缺席'
    内容:str
    耗时秒:float|None

    @staticmethod
    def 从原始(信封:dict)->思考片段:
        '读取思考片段的正文与可选耗时'
        return 思考片段(
            导出格式工具.读取必填字符串(信封,'content'),
            导出格式工具.读取非负数字(信封,'elapsed_secs'),
        )


@数据类(frozen=True)
class 搜索片段:
    '一次网页搜索。状态缺席表示已完成，2026-11-12 之前的导出没有这个字段'
    查询:tuple
    结果:tuple
    状态:str|None
    阶段标识:int|None

    @staticmethod
    def 从原始(信封:dict)->搜索片段:
        '读取搜索片段的查询、结果、状态与阶段'
        查询=导出格式工具.读取数组(信封,'queries')
        for 查询项 in 查询:
            if not isinstance(查询项,str):
                raise ValueError('queries 里必须都是字符串')
        结果=[
            检索结果.从原始(结果项)
            for 结果项 in 导出格式工具.读取数组(信封,'results')
        ]
        return 搜索片段(
            tuple(查询),
            tuple(结果),
            导出格式工具.读取文本(信封,'status'),
            导出格式工具.读取非负整数(信封,'stage_id'),
        )


@数据类(frozen=True)
class 打开片段:
    '一次打开网页。网址可以缺席，那是导出写在真正打开旁边的阶段标记'
    状态:str
    网址:str|None
    标题:str|None
    阶段标识:int|None

    @staticmethod
    def 从原始(信封:dict)->打开片段:
        '读取打开片段的打开状态、地址、标题与阶段'
        return 打开片段(
            导出格式工具.读取必填字符串(信封,'status'),
            导出格式工具.读取文本(信封,'url'),
            导出格式工具.读取文本(信封,'title'),
            导出格式工具.读取非负整数(信封,'stage_id'),
        )


@数据类(frozen=True)
class 链接片段:
    '一次 READ_LINK 的链接结果'
    结果:tuple

    @staticmethod
    def 从原始(信封:dict)->链接片段:
        '读取链接片段里的每一条结果'
        return 链接片段(tuple(
            链接结果.从原始(链接项)
            for 链接项 in 导出格式工具.读取数组(信封,'results')
        ))


@数据类(frozen=True)
class 文件片段:
    '用户这一问附带的文件'
    文件:tuple

    @staticmethod
    def 从原始(信封:dict)->文件片段:
        '读取文件片段里的每一个文件条目'
        return 文件片段(tuple(
            导出文件.从原始(文件项)
            for 文件项 in 导出格式工具.读取数组(信封,'files')
        ))


#片段类型到类的表。导出后来加的种类不在这张表里，导入时放行
片段类型表={
    'REQUEST':请求片段,
    'RESPONSE':回复片段,
    'TEMPLATE_RESPONSE':模板片段,
    'THINK':思考片段,
    'TOOL_SEARCH':搜索片段,
    'TOOL_OPEN':打开片段,
    'READ_LINK':链接片段,
    'FILE':文件片段,
}


################################ 消息与对话 ################################

@数据类(frozen=True)
class 导出消息:
    '一条已校验的消息树节点。片段信封是原始字典，到选择分支时才映射成已知片段'
    标识:int
    父标识:int|None
    角色:str
    状态:str
    插入时间文本:str
    片段信封:tuple

    @staticmethod
    def 从原始(数据:object)->导出消息:
        'parent_id 必须写出来，可以是 null；缺席说明导出写坏了'
        记录=导出格式工具.读取对象(数据,'消息必须是对象')
        标识=导出格式工具.读取非负整数(记录,'id')
        if 标识 is None:
            raise ValueError('消息 id 必须是非负整数')
        if 'parent_id' not in 记录:
            raise ValueError('消息缺少 parent_id')
        角色=导出格式工具.读取必填字符串(记录,'role')
        if 角色 not in ('USER','ASSISTANT'):
            raise ValueError('消息 role 无效')
        信封列表=[
            导出格式工具.读取对象(信封,'片段必须是对象')
            for 信封 in 导出格式工具.读取数组(记录,'fragments')
        ]
        return 导出消息(
            标识,
            导出格式工具.读取非负整数(记录,'parent_id'),
            角色,
            导出格式工具.读取必填字符串(记录,'status'),
            导出格式工具.读取必填字符串(记录,'inserted_at'),
            tuple(信封列表),
        )


@数据类(frozen=True)
class 对话文件:
    '一份已校验的对话文件。当前消息标识缺席时为 None，分支选择再回退到最大消息标识'
    标识:str
    标题:str|None
    当前消息标识:int|None
    消息:tuple

    @staticmethod
    def 从原始(数据:object)->对话文件:
        '标题与当前消息标识都可以缺席；消息逐个校验，树结构留到选择分支时再查'
        记录=导出格式工具.读取对象(数据,'对话文件必须是对象')
        return 对话文件(
            导出格式工具.读取必填字符串(记录,'id'),
            导出格式工具.读取文本(记录,'title'),
            导出格式工具.读取非负整数(记录,'current_message_id'),
            tuple(
                导出消息.从原始(消息项)
                for 消息项 in 导出格式工具.读取数组(记录,'messages')
            ),
        )


@数据类(frozen=True)
class 索引行:
    '索引里的一行，时间已经换成纪元毫秒，排序时不再解析文本'
    标识:str
    插入纪元毫秒:int
    更新纪元毫秒:int

    @staticmethod
    def 从原始(数据:object)->索引行:
        '一条索引行。两个时间都必须能解析，否则这条对话无法排位'
        记录=导出格式工具.读取对象(数据,'索引行必须是对象')
        插入于=导出格式工具.解析导出时间(
            记录['inserted_at'] if 'inserted_at' in 记录 else None,
        )
        更新于=导出格式工具.解析导出时间(
            记录['updated_at'] if 'updated_at' in 记录 else None,
        )
        if 插入于 is None or 更新于 is None:
            raise ValueError('inserted_at 与 updated_at 必须是可解析的导出时间')
        return 索引行(导出格式工具.读取必填字符串(记录,'id'),插入于,更新于)

    def 名次键(自身)->tuple:
        '最近更新优先，其次最近插入，再按标识'
        return (-自身.更新纪元毫秒,-自身.插入纪元毫秒,自身.标识)
