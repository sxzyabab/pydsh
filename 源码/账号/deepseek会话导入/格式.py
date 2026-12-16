'校验 DeepSeek 导出 JSON。只查导入会读的字段，不认识的片段类型放行'
import json,re
from datetime import datetime,timezone
from .类型 import 支持的导出格式版本
from .异常 import 导出来源错误,导出对话错误
__all__=[
    '解析导出时间','解析清单','解析索引','解析对话文件','解析已知片段',
    '导出消息','已知片段','导出文件','检索结果','链接结果','对话文件','索引行',
]

时间模式=re.compile(
    r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})\Z',
)
纪元=datetime(1970,1,1,tzinfo=timezone.utc)
已知片段类型=(
    'REQUEST','RESPONSE','THINK','TEMPLATE_RESPONSE','TOOL_SEARCH','TOOL_OPEN',
    'TOOL_FIND','READ_LINK','TOOL_IMAGE_SEARCH','PARTIAL_FILE_READ','TIP','FILE',
)

class 导出消息:
    '一条已校验的消息树节点'
    def __init__(自身,标识,父标识,角色,状态,插入于,片段):
        '记下标识、父节点、角色和原始片段信封'
        自身.标识=标识
        自身.父标识=父标识
        自身.角色=角色
        自身.状态=状态
        自身.插入于=插入于
        自身.片段=片段

class 已知片段:
    '导入会映射的一种片段。字段用中文属性'
    def __init__(自身,类型,**字段):
        '类型保持导出原文，其余字段按调用方给定的属性名挂上'
        自身.类型=类型
        for 键,值 in 字段.items():
            setattr(自身,键,值)

class 导出文件:
    'FILE 片段里的一个文件'
    def __init__(自身,标识,文件名,字节数,是图片,导出路径):
        '导出路径为空表示压缩包里没有对应字节'
        自身.标识=标识
        自身.文件名=文件名
        自身.字节数=字节数
        自身.是图片=是图片
        自身.导出路径=导出路径

class 检索结果:
    '一条网页搜索结果'
    def __init__(自身,网址,标题,摘要,发布于):
        '标题、摘要、发布于都可以空'
        自身.网址=网址
        自身.标题=标题
        自身.摘要=摘要
        自身.发布于=发布于

class 链接结果:
    '一条 READ_LINK 结果'
    def __init__(自身,网址,标题):
        '网址和标题都可以空'
        自身.网址=网址
        自身.标题=标题

class 对话文件:
    '一份已校验的对话文件'
    def __init__(自身,标识,标题,当前消息标识,消息):
        '当前消息标识缺席时为 None，分支选择再回退到最大消息标识'
        自身.标识=标识
        自身.标题=标题
        自身.当前消息标识=当前消息标识
        自身.消息=消息

class 索引行:
    '索引里的一行，时间已经换成纪元毫秒'
    def __init__(自身,标识,插入于,更新于):
        '插入于和更新于都是毫秒，排序时不再解析文本'
        自身.标识=标识
        自身.插入于=插入于
        自身.更新于=更新于

def 解析导出时间(文本):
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
    差=时刻.astimezone(timezone.utc)-纪元
    毫秒=差.days*86400000+差.seconds*1000+差.microseconds//1000
    if 毫秒<0:
        return None
    return 毫秒

def 解析json(字节):
    '把一条 JSON 文件解出来。不是 JSON 时没有结果'
    try:
        return json.loads(字节.decode('utf-8'))
    except (UnicodeDecodeError,json.JSONDecodeError):
        return None

def 是记录(值):
    '普通对象。数组不是'
    return isinstance(值,dict)

def 是整数(值):
    '布尔不算整数'
    return isinstance(值,int) and not isinstance(值,bool)

def 是数字(值):
    '布尔不算数字'
    return isinstance(值,(int,float)) and not isinstance(值,bool)

def 要求记录(值,说明):
    '不是对象就拒绝'
    if not 是记录(值):
        raise ValueError(说明)
    return 值

def 要求字符串(记录,键,说明):
    '键必须是字符串'
    if 键 not in 记录 or not isinstance(记录[键],str):
        raise ValueError(说明)
    return 记录[键]

def 可选文本(记录,键):
    '缺席、空或字符串都收。别的类型拒绝'
    if 键 not in 记录 or 记录[键] is None:
        return None
    if not isinstance(记录[键],str):
        raise ValueError(键+' 必须是字符串或空')
    return 记录[键]

def 可选阶段(记录):
    '缺席、空或整数阶段号'
    if 'stage_id' not in 记录 or 记录['stage_id'] is None:
        return None
    if not 是整数(记录['stage_id']):
        raise ValueError('stage_id 必须是整数或空')
    return 记录['stage_id']

def 解析清单(字节):
    '读 manifest.json。版本不是本导入器认识的那一版就拒绝整包'
    数据=解析json(字节)
    记录=数据 if 是记录(数据) else None
    版本=记录['export_format_version'] if 记录 is not None and 'export_format_version' in 记录 else None
    if not 是数字(版本) or 版本!=支持的导出格式版本:
        raise 导出来源错误(
            'unsupported-version',
            'manifest.json 必须声明 export_format_version '+str(支持的导出格式版本),
        )
    return 版本

def 解析索引(字节):
    '按最近更新给对话排位。读不出索引或一条都没有就拒绝整包'
    数据=解析json(字节)
    if not isinstance(数据,list):
        raise 导出来源错误('missing-index','压缩包里没有可读的 chat_session_index.json')
    行表={}
    for 行 in 数据:
        if not 是记录(行):
            raise 导出来源错误('missing-index','压缩包里没有可读的 chat_session_index.json')
        标识=行['id'] if 'id' in 行 else None
        if not isinstance(标识,str) or 标识=='':
            raise 导出来源错误('missing-index','压缩包里没有可读的 chat_session_index.json')
        插入于=解析导出时间(行['inserted_at'] if 'inserted_at' in 行 else None)
        更新于=解析导出时间(行['updated_at'] if 'updated_at' in 行 else None)
        if 插入于 is None or 更新于 is None:
            raise 导出来源错误('missing-index','压缩包里没有可读的 chat_session_index.json')
        if 标识 in 行表:
            continue
        行表[标识]=索引行(标识,插入于,更新于)
    if len(行表)==0:
        raise 导出来源错误('no-conversations','导出里没有可以导入的对话')
    结果=list(行表.values())
    结果.sort(key=名次键)
    return 结果

def 名次键(行):
    '最近更新优先，其次最近插入，再按标识'
    return (-行.更新于,-行.插入于,行.标识)

def 解析对话文件(字节):
    '解并校验一份对话文件'
    数据=解析json(字节)
    if 数据 is None:
        raise 导出对话错误('对话文件不是合法 JSON')
    try:
        return 对话自记录(数据)
    except ValueError as 错误:
        raise 导出对话错误('对话文件无效：'+str(错误)) from 错误

def 对话自记录(数据):
    '把一份对话对象收成消息树'
    记录=要求记录(数据,'对话文件必须是对象')
    标识=要求字符串(记录,'id','对话缺少 id')
    if 标识=='':
        raise ValueError('对话 id 是空的')
    标题=None
    if 'title' in 记录 and 记录['title'] is not None:
        if not isinstance(记录['title'],str):
            raise ValueError('title 必须是字符串或空')
        标题=记录['title']
    当前=None
    if 'current_message_id' in 记录 and 记录['current_message_id'] is not None:
        if not 是整数(记录['current_message_id']) or 记录['current_message_id']<0:
            raise ValueError('current_message_id 必须是非负整数或空')
        当前=记录['current_message_id']
    if 'inserted_at' not in 记录 or not isinstance(记录['inserted_at'],str):
        raise ValueError('inserted_at 必须是字符串')
    if 'messages' not in 记录 or not isinstance(记录['messages'],list):
        raise ValueError('messages 必须是数组')
    消息=[]
    for 项 in 记录['messages']:
        消息.append(消息自记录(项))
    return 对话文件(标识,标题,当前,消息)

def 消息自记录(数据):
    '校验一条消息的信封。片段内容留到映射时再查'
    记录=要求记录(数据,'消息必须是对象')
    if 'id' not in 记录 or not 是整数(记录['id']) or 记录['id']<0:
        raise ValueError('消息 id 必须是非负整数')
    父=None
    if 'parent_id' not in 记录:
        raise ValueError('消息缺少 parent_id')
    if 记录['parent_id'] is not None:
        if not 是整数(记录['parent_id']) or 记录['parent_id']<0:
            raise ValueError('parent_id 必须是非负整数或空')
        父=记录['parent_id']
    角色=要求字符串(记录,'role','消息缺少 role')
    if 角色 not in ('USER','ASSISTANT'):
        raise ValueError('消息 role 无效')
    状态=要求字符串(记录,'status','消息缺少 status')
    插入于=要求字符串(记录,'inserted_at','消息缺少 inserted_at')
    if 'fragments' not in 记录 or not isinstance(记录['fragments'],list):
        raise ValueError('fragments 必须是数组')
    片段=[]
    for 信封 in 记录['fragments']:
        包络=要求记录(信封,'片段必须是对象')
        if 'type' not in 包络 or not isinstance(包络['type'],str):
            raise ValueError('片段缺少 type')
        片段.append(包络)
    return 导出消息(记录['id'],父,角色,状态,插入于,片段)

def 解析已知片段(信封):
    '校验导入会映射的片段。不认识的类型没有结果'
    if 信封['type'] not in 已知片段类型:
        return None
    try:
        return 片段自记录(信封)
    except ValueError as 错误:
        raise 导出对话错误('片段 '+信封['type']+' 字段无效：'+str(错误)) from 错误

def 片段自记录(信封):
    '按 type 校验字段'
    类型=信封['type']
    #纯文本片段只要求 content
    if 类型=='REQUEST' or 类型=='RESPONSE' or 类型=='TEMPLATE_RESPONSE' or 类型=='TIP':
        return 已知片段(类型,内容=要求字符串(信封,'content','缺少 content'))
    #THINK 可带耗时
    if 类型=='THINK':
        耗时=None
        if 'elapsed_secs' in 信封 and 信封['elapsed_secs'] is not None:
            if not 是数字(信封['elapsed_secs']) or 信封['elapsed_secs']<0:
                raise ValueError('elapsed_secs 必须是非负数字或空')
            耗时=信封['elapsed_secs']
        return 已知片段(类型,内容=要求字符串(信封,'content','缺少 content'),耗时秒=耗时)
    #工具片段按各自字段校验，剩下的是 FILE
    if 类型=='TOOL_SEARCH':
        return 已知片段(
            类型,
            查询=字符串列表(信封,'queries'),
            结果=检索列表(信封),
            状态=可选状态(信封),
            阶段标识=可选阶段(信封),
        )
    if 类型=='TOOL_OPEN':
        网址=None
        if 'url' in 信封 and 信封['url'] is not None:
            if not isinstance(信封['url'],str):
                raise ValueError('url 必须是字符串或空')
            网址=信封['url']
        return 已知片段(
            类型,
            状态=要求字符串(信封,'status','缺少 status'),
            网址=网址,
            标题=可选文本(信封,'title'),
            阶段标识=可选阶段(信封),
        )
    if 类型=='TOOL_FIND':
        模式=None
        if 'pattern' in 信封 and 信封['pattern'] is not None:
            if not isinstance(信封['pattern'],str):
                raise ValueError('pattern 必须是字符串')
            模式=信封['pattern']
        return 已知片段(类型,状态=要求字符串(信封,'status','缺少 status'),模式=模式,阶段标识=可选阶段(信封))
    if 类型=='READ_LINK':
        return 已知片段(类型,结果=链接列表(信封))
    if 类型=='TOOL_IMAGE_SEARCH':
        if 'results' not in 信封 or not isinstance(信封['results'],list):
            raise ValueError('results 必须是数组')
        return 已知片段(类型,状态=要求字符串(信封,'status','缺少 status'),阶段标识=可选阶段(信封))
    if 类型=='PARTIAL_FILE_READ':
        if 'ratio' not in 信封 or not 是数字(信封['ratio']):
            raise ValueError('ratio 必须是数字')
        return 已知片段(类型,比例=信封['ratio'])
    return 已知片段(类型,文件=文件列表(信封))

def 可选状态(信封):
    '2026-11-12 之前的导出没有 status。缺了就按已完成处理'
    if 'status' not in 信封 or 信封['status'] is None:
        return None
    if not isinstance(信封['status'],str):
        raise ValueError('status 必须是字符串')
    return 信封['status']

def 字符串列表(记录,键):
    '一组字符串'
    if 键 not in 记录 or not isinstance(记录[键],list):
        raise ValueError(键+' 必须是数组')
    结果=[]
    for 项 in 记录[键]:
        if not isinstance(项,str):
            raise ValueError(键+' 里必须都是字符串')
        结果.append(项)
    return 结果

def 检索列表(记录):
    '搜索结果数组'
    if 'results' not in 记录 or not isinstance(记录['results'],list):
        raise ValueError('results 必须是数组')
    结果=[]
    for 项 in 记录['results']:
        行=要求记录(项,'搜索结果必须是对象')
        结果.append(检索结果(
            要求字符串(行,'url','搜索结果缺少 url'),
            可选文本(行,'title'),
            可选文本(行,'snippet'),
            可选文本(行,'published_at'),
        ))
    return 结果

def 链接列表(记录):
    '打开链接的结果数组'
    if 'results' not in 记录 or not isinstance(记录['results'],list):
        raise ValueError('results 必须是数组')
    结果=[]
    for 项 in 记录['results']:
        行=要求记录(项,'链接结果必须是对象')
        结果.append(链接结果(可选文本(行,'url'),可选文本(行,'title')))
    return 结果

def 文件列表(记录):
    'FILE 片段的文件数组'
    if 'files' not in 记录 or not isinstance(记录['files'],list):
        raise ValueError('files 必须是数组')
    结果=[]
    for 项 in 记录['files']:
        行=要求记录(项,'文件条目必须是对象')
        字节数=0
        if 'file_size' in 行 and 行['file_size'] is not None:
            if not 是整数(行['file_size']) or 行['file_size']<0:
                raise ValueError('file_size 必须是非负整数')
            字节数=行['file_size']
        if 'is_image' not in 行 or not isinstance(行['is_image'],bool):
            raise ValueError('is_image 必须是布尔值')
        路径=None
        if 'export_path' in 行 and 行['export_path'] is not None:
            if not isinstance(行['export_path'],str):
                raise ValueError('export_path 必须是字符串或空')
            路径=行['export_path']
        结果.append(导出文件(
            要求字符串(行,'id','文件缺少 id'),
            要求字符串(行,'file_name','文件缺少 file_name'),
            字节数,
            行['is_image'],
            路径,
        ))
    return 结果
