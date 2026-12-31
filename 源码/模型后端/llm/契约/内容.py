'内容块结构辅助'
from __future__ import annotations
lazy import json,math#引用字符串与 base64 长度
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....附件.附件 import 附件插件,请求图像附件,图像请求目标,投影尺寸

__all__=(#仅中文公开名
    '附件引用工具','内容投影工具','工具投影',
)

@数据类(frozen=True)
class 工具投影:
    '按路由投影后的消息与提供方工具声明'
    消息:tuple
    工具:tuple|None

class 附件引用工具:
    '图片与文件附件引用到模型可见文案的纯转换'
    @staticmethod
    def 引用串(值:object)->str:
        '带引号转义'
        return json.dumps(值,ensure_ascii=False)

    @staticmethod
    def 图片身份(引用:dict)->str:
        '附件展示身份'
        if 'name' not in 引用:
            return str(引用['attachmentId'])
        return f"{附件引用工具.引用串(引用['name'])} ({引用['attachmentId']})"

    @staticmethod
    def 扩展名(媒体类型:str)->str:
        '媒体类型到扩展名'
        if 媒体类型=='image/png':
            return '.png'
        if 媒体类型=='image/jpeg':
            return '.jpg'
        if 媒体类型=='image/webp':
            return '.webp'
        if 媒体类型=='image/gif':
            return '.gif'
        raise ValueError('媒体类型不认识：'+repr(媒体类型))

    @staticmethod
    def 归一化访问文案(引用:dict,访问:dict)->str:
        '只读副本路径与尺寸说明'
        return (
            f" 归一化副本（只读；可能会被缩放或重新编码）：{附件引用工具.引用串(访问['readonlyPath'])}"
            f" （{引用['width']}x{引用['height']}px，{引用['mediaType']}）。"
            ' 源尺寸、格式与字节大小可能不同。'
            f" 编辑前请复制到以 {附件引用工具.扩展名(引用['mediaType'])} 结尾的可写路径。"
        )

    @staticmethod
    def 解析图片附件访问(附件:附件插件,映射宿主路径:可调用,引用:dict)->dict|None:
        '把某一附件提供方的宿主对象位置桥进已挂载的工具执行世界'
        宿主路径=附件.图像宿主路径(引用)
        if 宿主路径 is None:
            return None
        只读路径=映射宿主路径(宿主路径)
        return None if 只读路径 is None else {'readonlyPath':只读路径}

    @staticmethod
    def 仅文本图片文案(引用:dict)->str:
        '不能接受某一持久图片引用的模型所看到的稳定文本'
        摘要=str(引用['attachmentId'])[len('sha256:'):len('sha256:')+8]#sha256 冒号后的前 8 位
        return f'[因该模型只接受文本而省略图片；附件 sha256:{摘要}]'

    @staticmethod
    def 请求图片句柄文案(引用:dict,版本:请求图像附件|图像请求目标|投影尺寸,访问:dict|None=None)->str:
        '某一精确请求图片的稳定面向模型句柄'
        预览=f"图片 {附件引用工具.图片身份(引用)}；请求预览 {版本.宽度}x{版本.高度}px。"
        if 访问 is None:
            return f'{预览} 它可能会被缩放或重新编码；源尺寸、格式与字节大小可能不同。'
        return 预览+附件引用工具.归一化访问文案(引用,访问)

    @staticmethod
    def 卸载图片文案(引用:dict,访问:dict|None=None)->str:
        '请求上限省略时的稳定按图占位'
        身份=f'为满足请求图片上限而省略图片；{附件引用工具.图片身份(引用)}。'
        if 访问 is None:
            return f'[{身份} 没有可用的本地归一化图片路径；如有需要请让用户重新附加。]'
        return f'[{身份}{附件引用工具.归一化访问文案(引用,访问)}]'

    @staticmethod
    def 文件句柄文案(引用:dict,只读路径:str|None)->str:
        '某一持久文件引用的稳定面向模型句柄'
        摘要=str(引用['attachmentId'])[len('sha256:'):len('sha256:')+8]#sha256 冒号后的前 8 位
        身份=f"文件 {附件引用工具.引用串(引用['name'])}（{引用['bytes']} 字节，sha256:{摘要}）"
        if 只读路径 is None:
            return f'[{身份} 已上传，但当前执行环境无法访问可读路径。若需要其内容，请报告这一限制；不要声称已经读过它。]'
        return (
            f'[{身份}：逐字只读副本保存在 {附件引用工具.引用串(只读路径)}。需要其内容时用文件工具读取该路径；'
            '修改前先复制到可写位置。把文件工作委托出去时，把这条已保存路径写进委托提示；'
            '只有与此执行环境相同的子智能体才能读取它。]'
        )

class 内容投影工具:
    '消息与内容块列表按路由或预算的投影与替换'
    @staticmethod
    def 内容含图片(内容:list)->bool:
        '有类型的模型内容是否含图片块'
        for 内容块 in 内容:
            if 内容块.get('type')=='image':
                return True
        return False

    @staticmethod
    def 内容含文件(内容:list)->bool:
        '有类型的模型内容是否含文件块'
        for 内容块 in 内容:
            if 内容块.get('type')=='file':
                return True
        return False

    @staticmethod
    def 替换文件为句柄(块列表:list,解析路径:可调用)->list:
        '把每个文件出现处替换成句柄文本'
        下一=None
        for 下标,内容块 in enumerate(块列表):
            if 内容块.get('type')=='file':
                if 下一 is None:
                    下一=list(块列表[:下标])
                下一.append({'type':'text','text':附件引用工具.文件句柄文案(内容块['attachment'],解析路径(内容块['attachment']))})
                continue
            if 下一 is not None:
                下一.append(内容块)
        return 块列表 if 下一 is None else 下一#没改过就交回原数组

    @staticmethod
    def 投影文件为文本(消息列表:list,解析路径:可调用)->list:
        '把持久文件历史投影成每条模型路由的确定性句柄文本'
        if not any(内容投影工具.内容含文件(消息.get('content') or []) for 消息 in 消息列表):
            return 消息列表
        结果=[]
        for 消息 in 消息列表:
            内容=内容投影工具.替换文件为句柄(消息.get('content') or [],解析路径)
            if 内容 is 消息.get('content'):
                结果.append(消息)
            else:
                结果.append({**消息,'content':内容})
        return 结果

    @staticmethod
    def base64长度(字节:int)->int:
        '原始图片字节的 Base64 长度，含填充'
        return math.ceil(字节/3)*4#按 3 字节一组

    @staticmethod
    def 收集图片长度(块列表:list,长度表:list,政策:dict):
        '按请求块顺序收集已表示图片长度'
        for 内容块 in 块列表:
            if 内容块.get('type')=='image':
                if 'byteLength' in 政策 and 政策['byteLength'] is not None:
                    字节=政策['byteLength'](内容块['attachment'])
                else:
                    字节=内容块['attachment']['bytes']
                长度表.append(内容投影工具.base64长度(字节) if 政策.get('representation')=='base64' else 字节)

    @staticmethod
    def 替换最旧图片(块列表:list,剩余:dict,占位:可调用)->list:
        '替换前 remaining.count 个图片出现处'
        下一=None
        for 下标,内容块 in enumerate(块列表):
            if 内容块.get('type')=='image' and 剩余['count']>0:
                剩余['count']-=1
                if 下一 is None:
                    下一=list(块列表[:下标])
                下一.append({'type':'text','text':占位(内容块['attachment'])})
                continue
            if 下一 is not None:
                下一.append(内容块)
        return 块列表 if 下一 is None else 下一#没改过就交回原数组

    @staticmethod
    def 替换图片为仅文本(块列表:list)->list:
        '为仅文本模型替换每个图片出现处'
        下一=None
        for 下标,内容块 in enumerate(块列表):
            if 内容块.get('type')=='image':
                if 下一 is None:
                    下一=list(块列表[:下标])
                下一.append({'type':'text','text':附件引用工具.仅文本图片文案(内容块['attachment'])})
                continue
            if 下一 is not None:
                下一.append(内容块)
        return 块列表 if 下一 is None else 下一#没改过就交回原数组

    @staticmethod
    def 替换卸载图片(块列表:list,占位:可调用)->list:
        '把每个 offloaded 出现处换成占位文本'
        下一=None
        for 下标,内容块 in enumerate(块列表):
            if 内容块.get('type')=='image' and 内容块.get('offloaded') is True:
                if 下一 is None:
                    下一=list(块列表[:下标])
                下一.append({'type':'text','text':占位(内容块['attachment'])})
                continue
            if 下一 is not None:
                下一.append(内容块)
        return 块列表 if 下一 is None else 下一#没改过就交回原数组

    @staticmethod
    def 投影卸载图片(消息列表:list,占位:可调用)->list:
        '把表面的已卸载出现投影成确定性文本；卸载集合是表面事实，占位文案由路由拥有'
        结果=[]
        for 消息 in 消息列表:
            内容=内容投影工具.替换卸载图片(消息.get('content') or [],占位)
            if 内容 is 消息.get('content'):
                结果.append(消息)
            else:
                结果.append({**消息,'content':内容})
        return 结果

    @staticmethod
    def 收集保留图片长度(块列表:list,长度表:list,政策:dict,版本字节:可调用):
        '按请求块顺序收集保留出现的已表示长度'
        for 内容块 in 块列表:
            if 内容块.get('type')=='image':
                if 内容块.get('offloaded') is True:
                    continue
                字节=版本字节(内容块)
                长度表.append(内容投影工具.base64长度(字节) if 政策.get('representation')=='base64' else 字节)

    @staticmethod
    def 必需图片卸载(消息列表:list,政策:dict,版本字节:可调用)->int:
        '在精确表示字节下，路由预算还要求再卸载多少张最旧保留出现；零表示已能放下'
        长度表=[]
        for 消息 in 消息列表:
            内容投影工具.收集保留图片长度(消息.get('content') or [],长度表,政策,版本字节)
        return 内容投影工具.卸载图片前缀张数(长度表,政策)

    @staticmethod
    def 投影图片为仅文本(消息列表:list)->list:
        '把持久图片历史投影成精确仅文本模型的确定性文本'
        if not any(内容投影工具.内容含图片(消息.get('content') or []) for 消息 in 消息列表):
            return 消息列表
        结果=[]
        for 消息 in 消息列表:
            内容=内容投影工具.替换图片为仅文本(消息.get('content') or [])
            if 内容 is 消息.get('content'):
                结果.append(消息)
            else:
                结果.append({**消息,'content':内容})
        return 结果

    @staticmethod
    def 卸载图片前缀张数(长度表:list,政策:dict)->int:
        '超出路由预算后按整张数与字节量子移除的最旧图片出现处张数'
        总计=sum(长度表)
        超额张数=0 if 'maxImages' not in 政策 else max(0,len(长度表)-政策['maxImages'])
        超额字节=0 if 'maxBytes' not in 政策 else max(0,总计-政策['maxBytes'])
        if 超额张数==0 and 超额字节==0:
            return 0
        张数量子=政策.get('countQuantum') if 政策.get('countQuantum') is not None else 1
        字节量子=政策.get('byteQuantum') if 政策.get('byteQuantum') is not None else 1
        移除张数=0 if 超额张数==0 else math.ceil(超额张数/张数量子)*张数量子
        移除字节=0 if 超额字节==0 else math.ceil(超额字节/字节量子)*字节量子
        张数=0
        移走字节=0
        for 图字节 in 长度表:
            字节目标满=(移除字节==0) or (移走字节>=移除字节 if 字节量子==1 else 移走字节>移除字节)
            if 张数>=移除张数 and 字节目标满:
                break
            移走字节+=图字节
            张数+=1
        return 张数

    @staticmethod
    def 按政策卸载请求图片(消息列表:list,政策:dict)->list:
        '返回确定性的瞬时投影：超出路由预算后替换最旧图片'
        长度表=[]
        for 消息 in 消息列表:
            内容投影工具.收集图片长度(消息.get('content') or [],长度表,政策)
        张数=内容投影工具.卸载图片前缀张数(长度表,政策)
        if 张数==0:
            return 消息列表
        剩余={'count':张数}#字典让替换函数改剩余张数
        结果=[]
        for 消息 in 消息列表:
            内容=内容投影工具.替换最旧图片(消息.get('content') or [],剩余,政策['placeholder'])
            if 内容 is 消息.get('content'):
                结果.append(消息)
            else:
                结果.append({**消息,'content':内容})
        return 结果

    @staticmethod
    def 去掉开发者消息(消息列表:list)->list:
        '不支持工具更新的路由不接收开发者消息'
        保留=[消息 for 消息 in 消息列表 if 消息.get('role')!='developer']
        if len(保留)==len(消息列表):
            return 消息列表
        return 保留

    @staticmethod
    def 工具声明表(工具列表:list|None,模式:str,历史:dict)->dict:
        '从会话折叠历史构造提供方声明，不改已记录的活动工具'
        声明={}
        for 工具 in 历史['tools']:
            声明[工具['name']]=工具
        for 更新 in 历史['updates']:
            for 工具 in 更新['additions']:
                if 工具['name'] not in 声明:
                    副本=dict(工具)
                    副本['deferLoading']=True#稍后在记录位置激活
                    声明[工具['name']]=副本
        if 模式=='in-history':#移除块只停用，不丢掉历史定义
            return 声明
        if 模式=='addition-only':#不能移除时，声明表必须去掉不活动工具
            活跃=set()
            if 工具列表 is not None:
                for 工具 in 工具列表:
                    活跃.add(工具['name'])
            for 名 in list(声明.keys()):
                if 名 not in 活跃:
                    del 声明[名]
            return 声明
        raise ValueError('内容模式不认识：'+repr(模式))

    @staticmethod
    def 投影工具更新(消息列表:list,工具列表:list|None,工具更新:str|None=None,历史:dict|None=None)->工具投影:
        '按路由声明的工具更新模式投影消息与提供方声明'
        #不支持工具更新时只要立即可用的工具，并丢掉开发者消息
        if 工具更新 is None:
            即时工具=工具列表
            if 工具列表 is not None and any(工具.get('deferLoading') is True for 工具 in 工具列表):
                即时工具=[]
                for 工具 in 工具列表:
                    副本=dict(工具)
                    副本.pop('deferLoading',None)
                    即时工具.append(副本)
            return 工具投影(
                tuple(内容投影工具.去掉开发者消息(消息列表)),
                None if 即时工具 is None else tuple(即时工具),
            )
        #没有历史就解析不了过去的更新定义
        if 历史 is None:
            return 工具投影(
                tuple(内容投影工具.去掉开发者消息(消息列表)),
                None if 工具列表 is None else tuple(工具列表),
            )
        消息号=set()
        for 消息 in 消息列表:
            if 消息.get('role')=='developer' and 'id' in 消息:
                消息号.add(消息['id'])
        #辅助前缀可能丢掉激活所需的更新，缺了就退回当前声明
        for 更新 in 历史['updates']:
            if 更新['messageId'] not in 消息号:
                return 工具投影(
                    tuple(内容投影工具.去掉开发者消息(消息列表)),
                    None if 工具列表 is None else tuple(工具列表),
                )
        声明=内容投影工具.工具声明表(工具列表,工具更新,历史)
        更新号=set(更新['messageId'] for 更新 in 历史['updates'])
        可用工具名=set()
        #推迟的基线要等第一次保留追加才算可用
        for 工具 in 历史['tools']:
            if 工具.get('deferLoading') is not True:
                可用工具名.add(工具['name'])
        投影=[]
        #更早的声明系列丢掉；追加只激活新工具，移除仅 in-history 停用，其它块保留
        for 消息 in 消息列表:
            if 消息.get('role')!='developer':
                投影.append(消息)
                continue
            if 消息.get('id') not in 更新号:
                continue
            内容=[]
            for 内容块 in 消息.get('content') or []:
                种类=内容块.get('type')
                if 种类=='tool-addition':
                    if 内容块.get('toolName') not in 声明 or 内容块.get('toolName') in 可用工具名:
                        continue
                    可用工具名.add(内容块['toolName'])
                    内容.append(内容块)
                elif 种类=='tool-removal':
                    if 工具更新!='in-history':
                        continue
                    if 内容块.get('toolName') not in 可用工具名:
                        continue
                    可用工具名.remove(内容块['toolName'])
                    内容.append(内容块)
                else:
                    内容.append(内容块)
            if len(内容)==0:
                continue
            原内容=消息.get('content') or []
            if len(内容)==len(原内容):
                投影.append(消息)
            else:
                投影.append({**消息,'content':内容})
        #长度相同还要逐条对身份，没变就交回原消息列表
        未变=len(投影)==len(消息列表)
        if 未变:
            下标=0
            while 下标<len(投影):
                if 投影[下标] is not 消息列表[下标]:
                    未变=False
                    break
                下标+=1
        return 工具投影(tuple(消息列表 if 未变 else 投影),tuple(声明.values()))
