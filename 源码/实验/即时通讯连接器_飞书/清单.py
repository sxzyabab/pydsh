'飞书与 Lark 应用要跑一个连接器机器人需要的权限项，以及发放这些项的平台链接'
from __future__ import annotations
import base64,gzip,json
from typing import Literal
from urllib.parse import quote,urlencode
from pydantic import BaseModel,ConfigDict,Field,ValidationError
from .异常 import 即时通讯连接器飞书协议错误

__all__=[
    '平台主机表','平台标识表','机器人选项','解析选项',
    '必需项','请求项','编码附加项','启动页地址','控制台地址','权限页地址',
]

平台主机表=frozendict({
    'feishu':frozendict({'open':'https://open.feishu.cn','accounts':'https://accounts.feishu.cn'}),
    'lark':frozendict({'open':'https://open.larksuite.com','accounts':'https://accounts.larksuite.com'}),
})
平台标识表=('feishu','lark')

class 机器人选项(BaseModel):
    '飞书机器人选项。缺席取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    平台:Literal['feishu','lark']=Field('feishu',alias='platform',description='平台标识')
    卡片流式:bool=Field(True,alias='cardStreaming',description='是否用流式卡片')
    回调:bool=Field(True,alias='callbacks',description='是否登记卡片回调')
    允许全体提及:bool|None=Field(
        None,alias='allowAtAll',description='是否允许 @全体；省略表示平台未表态')

    @classmethod
    def 校验数据(类,数据:object=None)->dict:
        '连接器统一按这个入口校验平台选项，交出浏览器侧认的字典'
        return 类.model_validate({} if 数据 is None else 数据).model_dump(by_alias=True)

必需权限=['im:message:send_as_bot','im:message.p2p_msg:readonly',
    'im:message.group_at_msg:readonly','im:resource']
可选权限=['application:application.app_version:readonly','im:message:readonly',
    'im:chat:read','im:message.reactions:read','im:message.reactions:write_only']
接收事件='im.message.receive_v1'
可选事件=['im.message.recalled_v1','im.message.reaction.created_v1','im.message.reaction.deleted_v1']
卡片回调='card.action.trigger'


def 解析选项(选项:object)->dict:
    '补上默认值并校验机器人选项；交出连接器认的字典'
    try:
        return 机器人选项.model_validate({} if 选项 is None else 选项).model_dump(by_alias=True)
    except ValidationError as 错误:
        raise 即时通讯连接器飞书协议错误(f'飞书机器人选项不合法：{错误}') from None


def 必需项(选项:dict)->dict:
    '一个机器人离了就跑不起来的权限、事件与回调；就绪检查报的就是这些'
    return {
        'scopes':list(必需权限),
        'events':[接收事件],
        'callbacks':[卡片回调] if 选项['callbacks'] is True else [],
    }


def 请求项(选项:dict)->dict:
    '新应用按这套选项创建时要带上的全部项：必需项与可选项'
    必需=必需项(选项)
    return {
        'scopes':必需['scopes']+list(可选权限),
        'events':必需['events']+list(可选事件),
        'callbacks':必需['callbacks'],
    }


def 编码附加项(项:dict)->str:
    '把权限项编码成创建页与启动页的 addons 查询参数：JSON、gzip，再取不带填充的 base64url'
    附加={
        'scopes':{'tenant':项['scopes'],'user':[]},
        'events':{'items':{'tenant':项['events'],'user':[]}},
        'callbacks':{'items':项['callbacks']},
    }
    文本=json.dumps(附加,ensure_ascii=False,separators=(',',':'))
    return base64.urlsafe_b64encode(gzip.compress(文本.encode('utf-8'))).decode('ascii').rstrip('=')


def 启动页地址(平台:str,应用标识:str,项:dict)->str:
    '人类在已有应用上补权限项并确认的那个页面'
    主机=平台主机表[平台]['open']
    return 主机+'/page/launcher?'+urlencode({
        'clientID':应用标识,
        'addons':编码附加项(项),
    })


def 控制台地址(平台:str,应用标识:str)->str:
    '一个应用的开发者后台页面，版本在那里发布'
    return 平台主机表[平台]['open']+'/app/'+quote(应用标识,safe='')


def 权限页地址(平台:str,应用标识:str)->str:
    '一个应用的权限页面，权限项与它们的审批都列在这里'
    return 平台主机表[平台]['open']+'/app/'+quote(应用标识,safe='')+'/auth'
