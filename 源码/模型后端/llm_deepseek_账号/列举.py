'DeepSeek GET /models：一次带鉴权的请求，并逐条解码。字段表是列出 JSON 里的对象，本构建模态是会发送的 text 与 image'
from __future__ import annotations
lazy import concurrent.futures,json,threading#正文读完等待与线程交接
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import urllib.request
lazy from functools import partial as 偏函数
lazy from urllib.error import HTTPError,URLError#状态与重定向
lazy from urllib.request import Request
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.超时 import 超时取值工具
lazy from ...工具.值 import 解析数据类,字段
lazy from ...基础设施.通用工具 import 是否整值数
lazy from ..llm import 应用身份,归属工具,语言模型错误
if 仅类型检查:
    from ....工具.超时 import 到点句柄

__all__=(
    '列举超时码','模型列举请求','模型列举','列举条目',
    '客户端要求','无客户端要求','需最低客户端版本','客户端要求无法读取',
    '能力事实','模型能力','可用模型能力','不可用模型能力',
)#仅中文公开名

本构建模态=('text','image')
列举超时码='MODEL_LISTING_TIMEOUT'
读取轮询秒=0.05#截止与正文谁先到的检查间隔

class 列举解码工具:
    '列出 JSON 里字段表的读取'
    @staticmethod
    def 读作字段表(字段值:object)->dict|None:
        '只接受 JSON 对象；数组与标量都不是字段表'
        if type(字段值) is dict:
            return 字段值
        return None

@数据类(frozen=True)
class 客户端要求:
    '一条列出条目对本构建声明的客户端要求'

    @classmethod
    def 从条目(类,条目:dict)->客户端要求:
        'client_requirements 缺席或没有本产品时无要求'
        if 'client_requirements' not in 条目:
            return 无客户端要求()
        要求表=列举解码工具.读作字段表(条目['client_requirements'])
        if 要求表 is None:
            return 客户端要求无法读取()
        产品=应用身份['product']
        if 产品 not in 要求表:
            return 无客户端要求()
        自家=列举解码工具.读作字段表(要求表[产品])
        if 自家 is None:
            return 客户端要求无法读取()
        if 'min_version' not in 自家:
            return 无客户端要求()
        版本=自家['min_version']
        if type(版本) is str and len(版本)>0:
            return 需最低客户端版本(版本)
        return 客户端要求无法读取()

@数据类(frozen=True)
class 无客户端要求(客户端要求):
    '没有对本构建声明最低版本'

@数据类(frozen=True)
class 需最低客户端版本(客户端要求):
    '本构建版本不低于它才提供这条模型'
    版本:str

@数据类(frozen=True)
class 客户端要求无法读取(客户端要求):
    '声明存在却读不出来，按不支持处理'

@数据类(frozen=True)
class 能力事实:
    '一条可用模型从列出里收下的能力'
    输入模态:tuple
    上下文窗口:int|None=None
    最大输出令牌:int|None=None
    系统提示更新:str|None=None

@数据类(frozen=True)
class 模型能力:
    '列出的模型能否被 Messages 驱动'

    @classmethod
    def 从条目(类,条目:dict)->模型能力:
        '没有 anthropic_messages、文本输出或受支持输入时不可用'
        if 'api_capabilities' in 条目:
            接口能力=列举解码工具.读作字段表(条目['api_capabilities'])
        else:
            接口能力=None
        if 接口能力 is not None and 'anthropic_messages' in 接口能力:
            消息=列举解码工具.读作字段表(接口能力['anthropic_messages'])
        else:
            消息=None
        if 消息 is None:
            return 不可用模型能力('未声明 api_capabilities.anthropic_messages')
        if 'output_modalities' not in 条目:#缺席默认文本
            输出=('text',)
        else:
            输出=类.筛选已知模态(条目['output_modalities'])
        if 输出 is None or 'text' not in 输出:
            return 不可用模型能力('未声明文本输出')
        if 'input_modalities' not in 条目:#缺席默认文本
            输入=('text',)
        else:
            输入=类.筛选已知模态(条目['input_modalities'])
        if 输入 is None or len(输入)==0:
            return 不可用模型能力('未声明 DeepSeek Harness 支持的输入模态')
        #窗口与输出上限：缺席合法，写了 null 或非正整数都不合法
        窗口=None
        窗口合法=True
        if 'context_window' in 条目:
            窗口声明=条目['context_window']
            if 是否整值数(窗口声明) and 窗口声明>0:
                窗口=int(窗口声明)
            else:
                窗口合法=False
        输出上限=None
        输出上限合法=True
        if 'max_output_tokens' in 条目:
            输出声明=条目['max_output_tokens']
            if 是否整值数(输出声明) and 输出声明>0:
                输出上限=int(输出声明)
            else:
                输出上限合法=False
        if not 窗口合法 or not 输出上限合法:
            return 不可用模型能力('声明了非法的 context_window 或 max_output_tokens')
        系统提示更新=None#没声明就不带
        if 'system_prompt_update' in 消息:
            更新=消息['system_prompt_update']
            系统提示更新='in-history' if 更新=='in-history' else 'leading-only'#其它都读成 leading-only
        return 可用模型能力(能力事实(输入,窗口,输出上限,系统提示更新))

    @staticmethod
    def 筛选已知模态(模态声明:object)->tuple|None:
        '按列出顺序去重；声明不是数组时为空'
        if type(模态声明) is not list:
            return None
        命中=[]
        for 模态项 in 模态声明:
            if 模态项 in 本构建模态 and 模态项 not in 命中:
                命中.append(模态项)
        return tuple(命中)

@数据类(frozen=True)
class 可用模型能力(模型能力):
    '声明了 Messages 驱动所需的能力'
    事实:能力事实

@数据类(frozen=True)
class 不可用模型能力(模型能力):
    '列出里缺了能驱动这条模型的条件'
    原因:str

@数据类(frozen=True)
class 列举条目:
    '一条有可用 id 的列出模型'
    标识:str
    要求:客户端要求
    能力:模型能力
    名称:str|None=None

@解析数据类(错误=偏函数(语言模型错误,码='INVALID_RESPONSE'))
class 模型列举:
    '一次 /models 解码：可用条目与跳过行数'
    条目:tuple=字段()
    跳过数:int=字段(最小值=0)

    @classmethod
    def 从原始(类,正文:object)->模型列举:
        """逐条解码一个 /models 正文。
        正文是已解析的 JSON。
        返回有可用 id 的条目，顺序与列出一致。
        没有 data 数组或没有可用条目时抛语言模型错误 INVALID_RESPONSE
        """
        正文根=列举解码工具.读作字段表(正文)
        数据=正文根['data'] if 正文根 is not None and 'data' in 正文根 else None
        if type(数据) is not list:
            raise 语言模型错误('DeepSeek 模型列表没有 "data" 数组','INVALID_RESPONSE')
        条目=[]
        见过的标识=set()
        for 列举行 in 数据:
            记录=列举解码工具.读作字段表(列举行)
            标识=记录['id'] if 记录 is not None and 'id' in 记录 else None
            if 记录 is None or type(标识) is not str or len(标识)==0 or 标识 in 见过的标识:
                continue
            见过的标识.add(标识)
            名称=None
            if 'name' in 记录 and type(记录['name']) is str and len(记录['name'])>0:
                名称=记录['name']
            条目.append(列举条目(
                标识,客户端要求.从条目(记录),模型能力.从条目(记录),名称))
        if len(条目)==0:
            raise 语言模型错误('DeepSeek 模型列表不含任何模型条目','INVALID_RESPONSE')
        return 类(tuple(条目),len(数据)-len(条目))#跳过数含无 id 与重复 id

class 拒绝重定向(urllib.request.HTTPRedirectHandler):
    '重定向即失败，凭据留在请求的源站。redirect_request 是 urllib 的钩子名，不可改'
    def redirect_request(自身,请求:object,文件对象:object,状态码:int,消息:str,响应头:object,新网址:str):
        '任何重定向都拒绝'
        raise URLError('已拒绝重定向')#不把目标地址写进消息

class 模型列举请求:
    '一次带鉴权的 GET /models 交换'
    打开器=urllib.request.build_opener(拒绝重定向())#替换默认跟随

    @classmethod
    def 发送(类,网址:str,鉴权头:dict,限制:到点句柄)->模型列举:
        """请求并解码一次模型列出。重定向失败，凭据留在请求的源站。
        网址是列出端点。
        鉴权头是该端点要带上的头。
        限制是这次交换的截止。
        返回解码后的列出。
        截止先到为 TIMEOUT，网络失败为 TRANSPORT，非 2xx 为 HTTP_<status>，非 JSON 为 INVALID_RESPONSE
        """
        请求对象=Request(网址,headers=类.组请求头(鉴权头),method='GET')
        状态,文本=类.读正文(请求对象,限制,网址)
        if 状态<200 or 状态>=300:
            raise 语言模型错误(
                网址+' answered HTTP '+str(状态),'HTTP_'+str(状态),{'status':状态})
        try:
            正文=json.loads(文本)
        except json.JSONDecodeError as 错误:
            raise 语言模型错误(网址+' 的回复不是 JSON','INVALID_RESPONSE',{'cause':错误})
        return 模型列举.从原始(正文)

    @classmethod
    def 读正文(类,请求对象:object,限制:到点句柄,网址:str)->tuple:
        '工作线程读完正文；截止先到就抛 TIMEOUT，其余传输失败抛 TRANSPORT'
        结果=concurrent.futures.Future()
        def 读取()->tuple:
            '打开并读完正文，HTTP 错误状态也先读正文'
            响应=None
            try:
                响应=类.打开器.open(请求对象)
                return 响应.status,响应.read().decode('utf-8','replace')
            except HTTPError as 错误:#非 2xx 仍是一份响应
                try:#先读正文，读失败才算传输失败
                    return 错误.code,错误.read().decode('utf-8','replace')
                finally:
                    try:
                        错误.close()
                    except Exception:#关闭失败不能替代已记下的正文或读错误
                        pass
            finally:
                if 响应 is not None:
                    try:
                        响应.close()
                    except Exception:#关闭失败不能替代已经记下的正文
                        pass
        def 交接():
            '把读取的结局交给等待方，异常也一并交出'
            try:
                结果.set_result(读取())
            except Exception as 错误:
                结果.set_exception(错误)
        threading.Thread(target=交接,daemon=True).start()
        try:
            while not 结果.done():#截止可能先于正文到达
                到期=超时取值工具.取超时原因(限制,列举超时码)
                if 到期 is not None:
                    raise 到期
                concurrent.futures.wait([结果],timeout=读取轮询秒)
            return 结果.result()
        except Exception as 错误:
            到期=超时取值工具.取超时原因(错误,列举超时码)#异常本身是本截止
            if 到期 is None:#否则看截止对象是否已到点
                到期=超时取值工具.取超时原因(限制,列举超时码)
            if 到期 is not None:
                raise 语言模型错误(
                    'DeepSeek 模型列表请求 '+网址+' 在 '+str(到期.timeoutMs)+' 毫秒后超时',
                    'TIMEOUT',{'cause':错误})
            raise 语言模型错误('无法到达 '+网址,'TRANSPORT',{'cause':错误})

    @staticmethod
    def 组请求头(鉴权头:dict)->dict:
        '归属头打底，调用方的鉴权头可以覆盖'
        请求头=dict(归属工具.归属头())
        请求头['accept']='application/json'
        请求头.update(鉴权头)
        return 请求头
