'把 harness 请求历史转换成 pi-ai 的 Context 词表'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.工具 import 二进制#base64 编解码
lazy from ...附件.附件 import 请求投影工具,图像请求目标
lazy from .. import llm
lazy from ..llm import 语言模型错误,需要卸载图片
lazy from .配置 import 默认请求图像素预算,默认请求图最大字节
lazy from .回放 import 回放工具
if 仅类型检查:
    from ...附件.附件 import 附件插件

@数据类(frozen=True)
class 系统提示拆分:
    '一次性系统提示，以及去掉前导系统消息后的对话'
    系统提示:object
    消息:tuple

@数据类(frozen=True)
class 请求图预算:
    '一张请求图的像素与字节上限'
    最大像素:int
    最大字节:int

@数据类(frozen=True)
class 图片转换上下文:
    '带图转换需要的附件、访问解析与预算'
    附件:object
    解析访问:object
    最大请求图字节:object=None
    请求图预算:object=None

__all__=(
    '上下文工具','系统提示拆分','请求图预算','图片转换上下文',
)#仅中文公开名

class 上下文工具:
    'harness 消息历史到派爱 Context 的转换'
    @staticmethod
    def 压平文本(消息:dict)->str:
        '拼接一条 harness 消息的文本块'
        片段=[]
        for 内容块 in 消息['content']:
            if 内容块['type']=='text':
                片段.append(内容块['text'])
        return ''.join(片段)

    @classmethod
    def 工具结果消息(类,消息:dict,工具名表:dict,内容:str|list)->dict:
        '把一等工具角色消息收成派爱 toolResult'
        if isinstance(内容,str):
            块列=[{'type':'text','text':内容 if 内容 else '（无输出）'}]
        else:
            块列=内容
        return {
            'role':'toolResult',
            'toolCallId':消息['toolCallId'],
            'toolName':工具名表[消息['toolCallId']] if 消息['toolCallId'] in 工具名表 else 'unknown',
            'content':块列,
            'isError':消息['isError'] if 'isError' in 消息 else False,
            'timestamp':0,
        }

    @staticmethod
    def 断言可支持历史(消息列表:list):
        '拒绝错位的工具变更块，以及不支持的图片角色和非文本系统消息'
        for 消息 in 消息列表:
            内容=消息.get('content') or []
            if 消息.get('role')!='developer':
                for 内容块 in 内容:
                    if 内容块.get('type')=='tool-addition' or 内容块.get('type')=='tool-removal':
                        raise 语言模型错误('工具变更块只能出现在开发者消息里','UNSUPPORTED_CONTENT')
            if 消息.get('role')!='user' and 消息.get('role')!='tool' and llm.内容投影工具.内容含图片(内容):
                raise 语言模型错误(
                    f"派爱无法表示角色为 {消息['role'] if 'role' in 消息 else None} 的历史消息里的图片",
                    'UNSUPPORTED_CONTENT',
                )
            if 消息.get('role')=='system':
                for 内容块 in 内容:
                    if 内容块.get('type')!='text':
                        raise 语言模型错误('派爱无法表示非文本的系统消息','UNSUPPORTED_CONTENT')

    @classmethod
    def 用户内容(类,块列:list,请求图:dict,解析访问:可调用)->str|list:
        '把用户或工具结果块转成派爱内容'
        内容=[]
        for 内容块 in 块列:
            类型=内容块['type']
            if 类型=='text':
                if len(内容块['text'])>0:
                    内容.append({'type':'text','text':内容块['text']})
            elif 类型=='image':
                引用=内容块['attachment']
                版本=请求图[引用['attachmentId']]
                内容.append({
                    'type':'text',
                    'text':llm.附件引用工具.请求图片句柄文案(引用,版本,解析访问(引用)),
                })
                内容.append({
                    'type':'image',
                    'data':二进制.转base64(版本.数据),
                    'mimeType':版本.媒体类型,
                })
        #全是文本时派爱要字符串，不要只含一块的数组
        if all(内容块['type']=='text' for 内容块 in 内容):
            return ''.join(内容块['text'] for 内容块 in 内容)
        return 内容

    @staticmethod
    def 收集图片引用(块列:list,引用表:dict):
        '收集未卸载图片引用'
        for 内容块 in 块列:
            if 内容块.get('type')=='image' and 内容块.get('offloaded') is not True:
                引用=内容块['attachment']
                引用表[引用['attachmentId']]=引用

    @classmethod
    def 准备请求图(类,消息列表:tuple,附件:附件插件,预算:请求图预算)->dict:
        '按出现顺序物化精确请求图版本'
        引用表={}
        for 消息 in 消息列表:
            类.收集图片引用(消息.get('content') or [],引用表)
        版本表={}
        for 引用 in 引用表.values():
            几何=请求投影工具.请求图像尺寸(引用['width'],引用['height'],预算.最大像素)
            目标=图像请求目标(几何.宽度,几何.高度,预算.最大字节,预算.最大字节)
            版本表[引用['attachmentId']]=附件.读取图像请求(引用,目标)
        return 版本表

    @staticmethod
    def 派工具(工具项:dict)->dict:
        '去掉 harness 激活标记后的派爱工具声明'
        return {
            'name':工具项['name'],
            'description':工具项['description'],
            'parameters':工具项['parameters'],
        }

    @classmethod
    def 工具列表(类,选项:dict)->list|None:
        '映射请求工具，推迟载入的声明不进入初始列表'
        if 'tools' not in 选项 or 选项['tools'] is None:
            return None
        映射=[]
        for 工具项 in 选项['tools']:
            if 工具项.get('deferLoading') is True:
                continue
            映射.append(类.派工具(工具项))
        return 映射

    @classmethod
    def 派上下文信封(类,系统提示:object,选项:dict,消息列表:list)->dict:
        '组装两条转换路径共用的请求级派爱上下文信封'
        工具=类.工具列表(选项)
        信封={'messages':消息列表}
        if 系统提示 is not None:
            信封['systemPrompt']=系统提示
        if 工具 is not None and len(工具)>0:
            信封['tools']=工具
        return 信封

    @classmethod
    def 拆分系统提示词(类,选项:dict)->系统提示拆分:
        '把一次性槽和前导系统历史拼成初始 systemPrompt'
        文本=[]
        #空串不当提示，避免发出空的 systemPrompt
        if 选项.get('system'):
            文本.append(选项['system'])
        对话=选项['messages']
        结束=0
        for 消息 in 对话:
            if 消息.get('role')!='system':
                break
            文本.append(类.压平文本(消息))
            结束+=1
        非空=[文本段 for 文本段 in 文本 if 文本段]
        系统提示='\n\n'.join(非空) if len(非空)>0 else None
        return 系统提示拆分(系统提示,tuple(对话[结束:]))

    @classmethod
    def 追加开发者(类,消息:dict,选项:dict,消息列表:list):
        '一条开发者事件收成一条系统更新，并解析投影后的工具声明'
        内容=[]
        新增=[]
        移除=[]
        #正文留下；工具增减要在当前工具表里对上声明
        for 内容块 in 消息.get('content') or []:
            类型=内容块.get('type')
            if 类型=='text':
                if len(内容块['text'])>0:
                    内容.append({'type':'text','text':内容块['text']})
            elif 类型=='tool-addition':
                工具=None
                for 工具项 in 选项.get('tools') or []:
                    if 工具项['name']==内容块['toolName']:
                        工具=工具项
                        break
                if 工具 is None:
                    raise 语言模型错误(f'工具更新指向未声明的工具 "{内容块["toolName"]}"','INVALID_REQUEST')
                新增.append(类.派工具(工具))
            elif 类型=='tool-removal':
                移除.append({'name':内容块['toolName']})
            else:
                raise 语言模型错误(f'派爱无法表示开发者内容 {类型}','UNSUPPORTED_CONTENT')
        #三种块都空就不占一条系统更新
        if len(内容)==0 and len(新增)==0 and len(移除)==0:
            return
        条目={'role':'system','content':内容,'timestamp':0}
        if len(新增)>0:
            条目['toolsAdded']=新增
        if len(移除)>0:
            条目['toolsRemoved']=移除
        消息列表.append(条目)

    @classmethod
    def 追加系统或助手(类,消息:dict,选项:dict,消息列表:list,工具名表:dict,回放降级:可调用|None=None)->bool:
        '开发者、系统与助手；吃掉则返回真'
        if 消息.get('role')=='developer':
            类.追加开发者(消息,选项,消息列表)
            return True
        #没折进初始提示的系统消息仍用系统角色
        if 消息.get('role')=='system':
            内容=类.压平文本(消息)
            if len(内容)>0:
                消息列表.append({'role':'system','content':内容,'timestamp':0})
            return True
        if 消息.get('role')=='assistant':
            助手=回放工具.转派助手(消息,回放降级)
            #记下调用 id 到工具名，后面的工具结果要靠它
            for 内容块 in 助手['content']:
                if 内容块['type']=='toolCall':
                    工具名表[llm.标识构造工具.调用标识(内容块['id'])]=内容块['name']
            消息列表.append(助手)
            return True
        return False

    @classmethod
    def 纯文本上下文(类,选项:dict,回放降级:可调用|None=None)->dict:
        '同步纯文本转换'
        类.断言可支持历史(选项['messages'])
        拆分=类.拆分系统提示词(选项)
        工具名表={}
        消息列表=[]
        for 消息 in 拆分.消息:
            if llm.内容投影工具.内容含图片(消息.get('content') or []):
                raise 语言模型错误('带图片的转换需要持久附件服务','UNSUPPORTED_CONTENT')
            if 类.追加系统或助手(消息,选项,消息列表,工具名表,回放降级):
                continue
            if 消息.get('role')=='tool':
                消息列表.append(类.工具结果消息(消息,工具名表,类.压平文本(消息)))
                continue
            消息列表.append({'role':'user','content':类.压平文本(消息),'timestamp':0})
        return 类.派上下文信封(拆分.系统提示,选项,消息列表)

    @classmethod
    def 带图片转派上下文(类,选项:dict,图片上下文:图片转换上下文,回放降级:可调用|None=None)->dict:
        '带精确请求图与卸载占位的转换'
        附件=图片上下文.附件
        解析访问=图片上下文.解析访问
        最大请求图字节=图片上下文.最大请求图字节
        #路由没给预算时用默认像素和单张字节上限
        if 图片上下文.请求图预算 is not None:
            预算=图片上下文.请求图预算
        else:
            预算=请求图预算(默认请求图像素预算,默认请求图最大字节)
        类.断言可支持历史(选项['messages'])
        拆分=类.拆分系统提示词(选项)
        请求图=类.准备请求图(拆分.消息,附件,预算)
        #给出 base64 上限时，算还要卸载多少张最旧的图
        if 最大请求图字节 is not None:
            def 版本字节(内容块:dict)->int:
                '按附件 id 取已物化版本的字节数'
                return 请求图[内容块['attachment']['attachmentId']].字节数
            还需=llm.内容投影工具.必需图片卸载(拆分.消息,{'representation':'base64','maxBytes':最大请求图字节},版本字节)
            if 还需>0:
                raise 需要卸载图片(
                    f'请求图片的 base64 超过 {最大请求图字节} 字节，还要卸载最旧的 {还需} 张',
                    {'offloadImages':还需},
                )

        def 卸载占位(引用:dict)->str:
            '卸载占位文案'
            return llm.附件引用工具.卸载图片文案(引用,解析访问(引用))
        #投影卸载占位后，按角色收成派爱消息
        精确消息=llm.内容投影工具.投影卸载图片(拆分.消息,卸载占位)
        工具名表={}
        消息列表=[]
        for 消息 in 精确消息:
            if 类.追加系统或助手(消息,选项,消息列表,工具名表,回放降级):
                continue
            if 消息.get('role')=='tool':
                消息列表.append(类.工具结果消息(消息,工具名表,类.用户内容(消息.get('content') or [],请求图,解析访问)))
                continue
            内容值=类.用户内容(消息.get('content') or [],请求图,解析访问)
            消息列表.append({'role':'user','content':内容值,'timestamp':0})
        return 类.派上下文信封(拆分.系统提示,选项,消息列表)

    @classmethod
    def 转派(类,选项:dict,图片上下文:图片转换上下文|None=None,回放降级:可调用|None=None)->dict:
        '把 harness 历史转换成派爱 Context'
        if 图片上下文 is None:
            return 类.纯文本上下文(选项,回放降级)
        return 类.带图片转派上下文(选项,图片上下文,回放降级)
