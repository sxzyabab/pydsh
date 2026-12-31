'一个展开区里按段落顺序翻译'
lazy import re
lazy from dataclasses import dataclass as 数据类#冻结值对象装饰器
lazy from ...工具.值 import 解析数据类,字段
lazy from ..机器翻译 import 翻译工具#UTF-16 码元长度

__all__=['思考翻译','翻译请求','翻译片段','翻译展示状态','翻译文本工具']


@数据类(frozen=True)
class 翻译片段:
    '原文里切出的一段，后缀是紧随的空白或段落分隔'
    文本:str
    后缀:str
    完成:bool

    def 需要翻译(自身,缓存):
        '已完成、非空白，且缓存里还没有这一段的译文'
        return 自身.完成 and 自身.文本.strip()!='' and 自身.文本 not in 缓存

    def 展示段(自身,缓存):
        '已完成且有缓存译文时用译文，否则保留原文，再接上后缀'
        if 自身.完成 and 自身.文本 in 缓存:
            内容=缓存[自身.文本]
        else:
            内容=自身.文本
        return 内容+自身.后缀


@数据类(frozen=True)
class 翻译展示状态:
    '控制器交给正文组件的展示快照'
    文本:str=''
    待定:bool=False
    失败:bool=False

    def 阶段(自身):
        '渲染器根节点上的阶段标记'
        if 自身.失败:
            return 'failed'
        if 自身.待定:
            return 'pending'
        return 'ready'

    def 采用原文(自身,看原文):
        '失败时强制显示原文，否则按读者的切换状态'
        return 看原文 or 自身.失败

    def 视图(自身,看原文):
        '根节点上标明当前看原文还是译文'
        if 自身.采用原文(看原文):
            return 'original'
        return 'translated'

    def 切换后看原文(自身,看原文):
        '失败时切回译文态（仍因失败显示原文），否则反转选择'
        return not (看原文 or 自身.失败)


@解析数据类(错误=ValueError)
class 翻译请求:
    '一次展示文本翻译请求；服务端解析前可带可选的源语言与会话标识'
    文本:str=字段(键名='text')
    目标语言:str=字段(键名='targetLanguage')
    提供方:str|None=字段(键名='provider',默认值=None)
    源语言:str|None=字段(键名='sourceLanguage',默认值=None)
    会话标识:str|None=字段(键名='sessionId',默认值=None)

    def 转解析输入(自身,提供方):
        '交给 translator.resolve 的线协议字典；缺席的可选键不补 null'
        请求={'text':自身.文本,'targetLanguage':自身.目标语言,'provider':提供方}
        if 自身.源语言 is not None:
            请求['sourceLanguage']=自身.源语言
        if 自身.会话标识 is not None:
            请求['sessionId']=自身.会话标识
        return 请求

    def 带会话(自身,会话标识):
        '返回带上本次会话标识的新请求，原请求不变'
        return 翻译请求(文本=自身.文本,目标语言=自身.目标语言,提供方=自身.提供方,源语言=自身.源语言,会话标识=会话标识)


class 翻译文本工具:
    '思考文本按段落和 UTF-16 上限切成翻译片段'
    段落分隔模式=re.compile(r'\r?\n(?:[\t ]*\r?\n)+')
    空白尾随模式=re.compile(r'\s+\S*\Z',re.ASCII)
    前导空白模式=re.compile(r'^\s+',re.ASCII)

    @staticmethod
    def 按码元切(片段,起,止=None):
        '按 UTF-16 码元切片，不拆开代理对'
        原始=片段.encode('utf-16-le')
        if 止 is None:
            止=len(原始)//2#切到末尾
        return 原始[起*2:止*2].decode('utf-16-le')

    @classmethod
    def 切分片段(类,文本,进行中,最大字符):
        '空行分段，超长段按上限切并尽量落在空白上'
        起点=0
        结果=[]
        while True:
            匹配=类.段落分隔模式.search(文本,起点)
            if 匹配 is None:
                段尾=len(文本)
            else:
                段尾=匹配.start()
            剩余=文本[起点:段尾]
            #超长段按 UTF-16 上限切，并尽量落在空白上
            while 翻译工具.码元数(剩余)>最大字符:
                切点=最大字符
                if 切点>=1:
                    原始=剩余.encode('utf-16-le')
                    单元=int.from_bytes(原始[(切点-1)*2:切点*2],'little')
                    if 0xD800<=单元<=0xDBFF:
                        切点=切点-1#不拆开代理对
                前段=类.按码元切(剩余,0,切点)
                空白=类.空白尾随模式.search(前段)
                if 空白 is not None:
                    空白位=翻译工具.码元数(前段[:空白.start()])
                    if 空白位>0:
                        切点=空白位
                来源=类.按码元切(剩余,0,切点)
                剩余=类.按码元切(剩余,切点)
                前导=类.前导空白模式.match(剩余)
                if 前导 is None:
                    后缀=''
                else:
                    后缀=前导.group(0)
                剩余=剩余[len(后缀):]
                结果.append(翻译片段(文本=来源,后缀=后缀,完成=True))
            #这一段的后缀是分隔空白；还在增长的尾段先标未完成
            if 匹配 is None:
                段后缀=''
            else:
                段后缀=匹配.group(0)
            完成=匹配 is not None or not 进行中
            结果.append(翻译片段(文本=剩余,后缀=段后缀,完成=完成))
            if 匹配 is None:
                break
            起点=匹配.end()
        return tuple(结果)


class 思考翻译:
    '一个展开区的请求顺序、过期结果与展示缓存'
    def __init__(自身,选择,最大字符,翻译,发布):
        '记下提供方、语言、上限和发布回调'
        自身.选择=选择#已解析的提供方与实际目标语言
        自身.最大字符=最大字符#单次 UTF-16 上限
        自身.翻译=翻译
        自身.发布=发布
        自身.缓存={}#原文到译文
        自身.片段表=()
        自身.待定=False#有请求在途
        自身.失败=False

    def 更新(自身,文本,进行中):
        '采用当前原文，并排上新完成的片段'
        自身.片段表=翻译文本工具.切分片段(文本,进行中,自身.最大字符)
        自身.发出()
        自身.运行()

    def 重试(自身):
        '失败后重试尚未翻译的片段'
        自身.失败=False
        自身.运行()

    def 下一段(自身):
        '下一个已完成、非空白、尚未缓存的片段'
        for 片段 in 自身.片段表:
            if 片段.需要翻译(自身.缓存):
                return 片段
        return None

    def 发出(自身):
        '已完成片段用缓存译文，未完成片段保留原文'
        展示段=[]
        for 片段 in 自身.片段表:
            展示段.append(片段.展示段(自身.缓存))
        自身.发布(翻译展示状态(文本=''.join(展示段),待定=自身.待定,失败=自身.失败))

    def 运行(自身):
        '串行翻译已完成且未缓存的片段'
        #已有在途或已经失败时，这次先不开始
        if 自身.待定 or 自身.失败:
            return
        待译片段=自身.下一段()
        if 待译片段 is None:
            return#没有已完成且未缓存的片段
        自身.待定=True
        自身.发出()
        try:
            #逐段翻译，每段译完就写缓存并发布
            while 待译片段 is not None:
                请求=翻译请求(文本=待译片段.文本,提供方=自身.选择.提供方,目标语言=自身.选择.目标语言)
                译文=自身.翻译(请求)
                自身.缓存[待译片段.文本]=译文
                自身.发出()
                待译片段=自身.下一段()
        except Exception:
            自身.失败=True
        finally:
            #无论成败都结束在途，并发布最终状态
            自身.待定=False
            自身.发出()
