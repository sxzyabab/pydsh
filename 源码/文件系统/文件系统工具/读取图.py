'面向模型的 read_image 工具：读取 PNG/JPEG/WebP/GIF 文件，经附件服务持久提交其字节，并返回图像块'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...附件.附件 import 图像准入错误,保存图像附件
from ...内核.工具 import 工具定义工具
from dataclasses import dataclass as 数据类
from .读取目标 import 读取目标解析器
from ..文件系统 import 文件系统错误,存在观察载荷
from .异常 import 工具文件系统错误,失败收成工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

图像扩展名={#声明的媒体类型；附件服务的魔数校验仍是权威
    '.png':'image/png',
    '.jpg':'image/jpeg',
    '.jpeg':'image/jpeg',
    '.webp':'image/webp',
    '.gif':'image/gif',
}

@数据类(frozen=True)
class 原始尺寸:
    '缩小前的原图宽高。只在附件服务缩小过落盘图像时出现'
    宽:int
    高:int

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'width':自身.宽,'height':自身.高}

@数据类(frozen=True)
class 图像引用:
    '一张已保存图像的引用。原图尺寸只在附件服务缩小过时才有'
    附件标识:str
    媒体类型:str
    字节数:int
    宽度:int
    高度:int
    名称:str|None=None
    原始尺寸:原始尺寸|None=None

    @classmethod
    def 从原始(类,图像:dict)->图像引用:
        '结果值里的 image 字典进本层只转这一次'
        if 'name' in 图像 and 图像['name'] is not None:
            名称=图像['name']
        else:
            名称=None
        尺寸=None
        if 'originalDimensions' in 图像 and 图像['originalDimensions'] is not None:
            原图=图像['originalDimensions']
            原始宽=原图['width']
            原始高=原图['height']
            if 原始宽 is not None and 原始高 is not None:
                尺寸=原始尺寸(原始宽,原始高)
        return 类(
            图像['attachmentId'],图像['mediaType'],图像['bytes'],
            图像['width'],图像['height'],名称,尺寸,
        )

    @property
    def 原始宽(自身)->int|None:
        '原图宽度；没有原图尺寸时为空'
        return None if 自身.原始尺寸 is None else 自身.原始尺寸.宽

    @property
    def 原始高(自身)->int|None:
        '原图高度；没有原图尺寸时为空'
        return None if 自身.原始尺寸 is None else 自身.原始尺寸.高

    def 是否缩小过(自身)->bool:
        '附件服务给过原图尺寸就说明落盘前缩小过'
        return 自身.原始尺寸 is not None

    def 转字典(自身)->dict:
        '写成线协议字典。没有名称或原图尺寸时省略'
        结果={
            'attachmentId':自身.附件标识,
            'mediaType':自身.媒体类型,
            'bytes':自身.字节数,
            'width':自身.宽度,
            'height':自身.高度,
        }
        if 自身.名称 is not None:
            结果['name']=自身.名称
        if 自身.原始尺寸 is not None:
            结果['originalDimensions']=自身.原始尺寸.转字典()
        return 结果

class 图像路径工具:
    '按路径拼写判断声明的图像类型'

    @staticmethod
    def 获取基名(路径:str)->str:
        '正斜杠与反斜杠都是分隔符'
        return 路径[max(路径.rfind('/'),路径.rfind('\\'))+1:]

    @staticmethod
    def 获取扩展名(路径:str)->str:
        '点文件没有扩展名'
        基名=图像路径工具.获取基名(路径)
        点位=基名.rfind('.')
        if 点位<=0:
            return ''
        return 基名[点位:]

    @staticmethod
    def 路径图像类型(文件路径:str)->str|None:
        '按扩展名给出声明的图像媒体类型'
        return 图像扩展名.get(图像路径工具.获取扩展名(文件路径).lower())

class 图像签名工具:
    '按文件开头的签名识别受支持的图像媒体类型'

    @staticmethod
    def 字节相符(数据:bytes,偏移:int,期望:tuple)->bool:
        '从偏移起是否逐字节相等'
        if len(数据)<偏移+len(期望):
            return False
        下标=0
        while 下标<len(期望):
            if 数据[偏移+下标]!=期望[下标]:
                return False
            下标+=1
        return True

    @staticmethod
    def 文本相符(数据:bytes,偏移:int,文本:str)->bool:
        '从偏移起是否为这段 ASCII'
        if len(数据)<偏移+len(文本):
            return False
        下标=0
        while 下标<len(文本):
            if 数据[偏移+下标]!=ord(文本[下标]):
                return False
            下标+=1
        return True

    @staticmethod
    def 嗅探图像媒体类型(数据:bytes)->str|None:
        '按文件签名识别受支持的图像媒体类型'
        if 图像签名工具.字节相符(数据,0,(0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a)):#PNG 签名
            return 'image/png'
        if 图像签名工具.字节相符(数据,0,(0xff,0xd8,0xff)):#JPEG 签名
            return 'image/jpeg'
        if 图像签名工具.文本相符(数据,0,'GIF87a') or 图像签名工具.文本相符(数据,0,'GIF89a'):
            return 'image/gif'
        if 图像签名工具.文本相符(数据,0,'RIFF') and 图像签名工具.文本相符(数据,8,'WEBP'):
            return 'image/webp'
        return None

class 图像路由断言工具:
    '读图之前确认当前模型路由声明了图像输入'

    @staticmethod
    def 断言图像路由(上下文:上下文,执行:工具执行,请求路径:str):
        '路由或图像能力未知时直接拒绝，不留给适配器'
        智能体=执行.智能体
        路由配置=None
        if 智能体 is not None:
            请求头=智能体.session.请求头()
            if 请求头 is not None and 'config' in 请求头:
                路由配置=请求头['config']
        提供方=路由配置['provider'] if 路由配置 is not None and 'provider' in 路由配置 else None
        模型=路由配置['model'] if 路由配置 is not None and 'model' in 路由配置 else None
        if 提供方 is None and 智能体 is not None:
            选项=智能体.options
            提供方=选项['provider'] if 选项 is not None and 'provider' in 选项 else None
        if 模型 is None and 智能体 is not None:
            选项=智能体.options
            模型=选项['model'] if 选项 is not None and 'model' in 选项 else None
        语言模型=上下文.获取服务('llm',False)
        if 提供方 is None or 模型 is None or 语言模型 is None:
            raise 工具文件系统错误('无法把「'+请求路径+'」当作图像读取：当前模型路由无法解析')
        现行=语言模型.解析模型信息(提供方,模型)
        输入模态=None if 现行 is None else 现行.输入模态
        if 输入模态 is None or 'image' not in 输入模态:
            raise 工具文件系统错误('无法把「'+请求路径+'」当作图像读取：模型「'+模型+'」未声明图像输入；请改用支持图像的模型来读取图像')

class 读取图输出格式化工具:
    '读图的模型可见信封，以及信封旁边的图像块'

    @staticmethod
    def 值转图像引用(图像:dict)->dict:
        '把保存结果收成图像块上的附件引用。有原图尺寸时一并拷走'
        return 图像引用.从原始(图像).转字典()

    @staticmethod
    def 格式化读取图输出(展示路径:str,图像:图像引用)->str:
        '缩小过时写明原图像素，以及坐标要乘的倍率'
        缩小=''
        if 图像.是否缩小过():
            横向=format(图像.原始宽/图像.宽度,'.2f')
            纵向=format(图像.原始高/图像.高度,'.2f')
            if 横向==纵向:
                建议='把坐标乘以 '+横向
            else:
                建议='把 x 坐标乘以 '+横向+'，把 y 坐标乘以 '+纵向
            缩小='（已从 '+str(图像.原始宽)+'x'+str(图像.原始高)+' 像素缩小；'+建议+'，以便在原文件中定位特征）'
        return '<path>'+展示路径+'</path>\n<type>image</type>\n<content>\n'+图像.媒体类型+' 图像，'+str(图像.宽度)+'x'+str(图像.高度)+' 像素，'+str(图像.字节数)+' 字节'+缩小+'\n</content>'

    @staticmethod
    def 读取图内容(读图结果:dict)->list:
        '文本信封旁边再放一个图像块'
        图像=图像引用.从原始(读图结果['image'])
        return [
            {'type':'text','text':读取图输出格式化工具.格式化读取图输出(读图结果['path'],图像)},
            {'type':'image','attachment':图像.转字典()},
        ]

class 读取图工具:
    '登记 read_image 工具：先过门控，再读字节并提交附件'

    @staticmethod
    def 应用读取图工具(上下文:上下文,启用:bool=True):
        '注册 read_image。读盘之前先检查附件服务和当前路由是否接受图像；禁用时仍登记并返回明确错误。'
        def 渲染(参数:dict,结果值:dict)->list:
            return 读取图输出格式化工具.读取图内容(结果值)
        def 呈现元数据(_参数:dict,结果值:dict)->dict:
            '图像已在结果内容里，meta 只留路径'
            return {'path':结果值['path']}
        def 并发安全(参数:dict)->bool:
            '附件按内容寻址写入，重复提交是同一次'
            return True
        def 执行(参数:dict,执行上下文:工具执行)->dict:
            #读盘之前拒绝坏路径、非图像扩展名、缺失的附件服务和不能看图的路由
            try:
                if not 启用:
                    raise 工具文件系统错误('read_image 工具已被禁用')
                if len(参数['file_path'].strip())==0:
                    raise 工具文件系统错误('file_path 必须是非空字符串')
                扩展名=图像路径工具.获取扩展名(参数['file_path']).lower()
                声明类型=图像路径工具.路径图像类型(参数['file_path'])
                if 声明类型 is None and 扩展名!='':
                    raise 工具文件系统错误('无法读取「'+参数['file_path']+'」：扩展名 '+扩展名+' 不是受支持的图像格式；read_image 接受 PNG/JPEG/WebP/GIF 文件，也包括没有扩展名但属于这些格式的文件')
                附件=上下文.获取服务('attachments',False)
                if 附件 is None:
                    raise 工具文件系统错误('无法把「'+参数['file_path']+'」当作图像读取：未挂载附件服务')
                限额=附件.图像限额
                if 声明类型 is not None and 声明类型 not in 限额.媒体类型:
                    raise 工具文件系统错误('无法读取「'+参数['file_path']+'」：此部署不接受 '+声明类型+' 图像')
                图像路由断言工具.断言图像路由(上下文,执行上下文,参数['file_path'])
                #门控通过后才解析路径并读取字节
                解析结果=读取目标解析器.解析普通读取目标(上下文,执行上下文,参数['file_path'])
                目标=解析结果.目标
                信息=解析结果.信息
                字节上限=min(限额.单图最大字节,限额.每消息最大字节)#取更严的上限
                数据=上下文.fs.读取字节(目标,字节上限)
                媒体类型=声明类型 if 声明类型 is not None else 图像签名工具.嗅探图像媒体类型(数据)#无扩展名时看签名
                if 媒体类型 is None:
                    raise 工具文件系统错误('无法读取「'+目标.展示路径+'」：文件内容不是受支持的图像格式；read_image 接受 PNG/JPEG/WebP/GIF')
                if 声明类型 is None and 媒体类型 not in 限额.媒体类型:
                    raise 工具文件系统错误('无法读取「'+目标.展示路径+'」：此部署不接受 '+媒体类型+' 图像')
                try:
                    引用=附件.保存图像(保存图像附件(数据=数据,媒体类型=媒体类型,名称=图像路径工具.获取基名(目标.展示路径)))
                except 图像准入错误 as 准入错误:
                    #附件在抛出处已写完整事实（上限多少、实际多少、声明什么），这里只补路径
                    raise 工具文件系统错误(
                        '无法读取「'+目标.展示路径+'」：'+str(准入错误)
                    ) from 准入错误
                上下文.广播('fs/observed',目标,存在观察载荷(信息.版本),执行上下文)
                原图尺寸=None if 引用.原始宽 is None or 引用.原始高 is None else 原始尺寸(引用.原始宽,引用.原始高)
                图像=图像引用(
                    引用.附件标识,引用.媒体类型,引用.字节数,引用.宽度,引用.高度,
                    引用.名称,原图尺寸,
                )
                return {'path':上下文.fs.进程路径(目标),'image':图像.转字典()}
            except (文件系统错误,工具文件系统错误) as 错误:
                失败收成工具.收成工具失败(错误)
        def 呈现调用(参数:dict)->dict:
            '调用卡片指向这个图像路径'
            return {
                'card':'generic',
                'title':'读取图像 '+参数['file_path'],
                'kind':'read',
                'locations':[{'path':参数['file_path']}],
            }
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'read_image',
            'description':'读取 PNG/JPEG/WebP/GIF 文件并返回图像本身。大图会自动缩小；不要为了查看图像而安装图像库或制作缩略图。',
            'parameters':{
                'file_path':{'type':'string','required':True,'description':'图像文件路径，由文件系统后端解析。'},
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'path':{'type':'string','required':True},
                        'image':{
                            'type':'object',
                            'additionalProperties':False,
                            'required':True,
                            'properties':{
                                'attachmentId':{'type':'string','required':True},
                                'mediaType':{'type':'string','enum':['image/png','image/jpeg','image/webp','image/gif'],'required':True},
                                'bytes':{'type':'integer','required':True},
                                'width':{'type':'integer','required':True},
                                'height':{'type':'integer','required':True},
                                'name':{'type':'string'},
                                'originalDimensions':{
                                    'type':'object',
                                    'additionalProperties':False,
                                    'properties':{
                                        'width':{'type':'integer','required':True},
                                        'height':{'type':'integer','required':True},
                                    },
                                },
                            },
                        },
                    },
                },
                'render':渲染,
                'presentationMeta':呈现元数据,
            },
            'isConcurrencySafe':并发安全,
            'execute':执行,
            'presentCall':呈现调用,
        }))
