'报告周期、活动区间和给人看的时长。旧报告上读不出的策略按未知处理'
import json
from .策略 import 历史毫秒,分钟毫秒

__all__=[
    '合并区间','活动区间','报告区间','已存周期','报告周期','报告周期合法',
    '格式化周期','格式化时长','一天毫秒',
]

解码=json.loads
秒毫秒=1000
一天毫秒=24*60*分钟毫秒
小时毫秒=60*分钟毫秒


def 合并区间(区间表):
    '把记录到的区间并成有序、互不重叠的一段。空隙里不补活动'
    有序=sorted(区间表,key=_起点)
    结果=[]
    for 起点,终点 in 有序:
        if 终点<=起点:
            continue
        if len(结果)>0 and 起点<=结果[-1][1]:
            结果[-1][1]=max(结果[-1][1],终点)
        else:
            结果.append([起点,终点])
    return 结果


def _起点(区间):
    '排序只看起点'
    return 区间[0]


def 活动区间(活动,起点,终点):
    '公开轮次括号是时间依据。还没结束的轮次在请求的上界处截断'
    开放=活动['open']
    来源=list(活动['ranges'])
    if 开放 is not None:
        来源.append([开放,终点])
    裁剪=[]
    for 甲,乙 in 来源:
        左=max(甲,起点)
        右=min(乙,终点)
        if 右>左:
            裁剪.append([左,右])
    return 合并区间(裁剪)


def 报告区间(报告,活动):
    '已保存的区间不再改写。旧报告可以靠还留着的会话活动补出来'
    if 'ranges' in 报告 and 报告['ranges'] is not None:
        return 报告['ranges']
    if 活动 is None or 报告['start']<活动['start']:
        return None
    return 活动区间(活动,报告['start'],报告['end'])


def 已存周期(报告):
    '设置变了以后，旧报告仍用它写下时的名义周期'
    try:
        值表=解码(报告['policy'])
    except (TypeError,ValueError,json.JSONDecodeError):
        return None
    if not isinstance(值表,list) or len(值表)<1 or len(值表)>5:
        return None
    if 报告['level']>=len(值表):
        return None
    周期=1
    下标=0
    while 下标<=报告['level']:
        因子=值表[下标]
        if isinstance(因子,bool) or not isinstance(因子,(int,float)):
            return None
        if 因子<=0 or 因子>一天毫秒:
            return None
        周期=round(周期*因子)
        下标+=1
    return 周期


def 报告周期(策略):
    '每一层的最短经过时间。真正的工作时长另外算'
    周期表=[策略['intervalMs']]
    周期=策略['intervalMs']
    for 因子 in 策略['rollupFactors']:
        周期=round(周期*因子)
        周期表.append(周期)
    return 周期表


def 报告周期合法(周期表):
    '每一层都得在子报告过期之前还能排到'
    if len(周期表)<1 or len(周期表)>5:
        return False
    基底=周期表[0]
    if 基底>一天毫秒:
        return False
    上一=0
    for 周期 in 周期表:
        if isinstance(周期,bool) or not isinstance(周期,int):
            return False
        if 周期<分钟毫秒 or 周期>历史毫秒 or 周期<=上一:
            return False
        上一=周期
    return True


def 格式化周期(毫秒):
    '配置里的周期，给界面看的短标签'
    if 毫秒>=一天毫秒:
        单位='d'
        大小=一天毫秒
    elif 毫秒>=小时毫秒:
        单位='h'
        大小=小时毫秒
    elif 毫秒>=分钟毫秒:
        单位='m'
        大小=分钟毫秒
    else:
        单位='s'
        大小=秒毫秒
    return str(round(毫秒/大小,2))+单位


def 格式化时长(毫秒):
    '经过时间。不把分钟写成会跳动的小数'
    秒=max(0,毫秒//秒毫秒)
    分钟秒=分钟毫秒//1000
    小时秒=小时毫秒//1000
    if 秒<分钟秒:
        return str(秒)+'s'
    if 秒<小时秒:
        return str(秒//分钟秒)+'m '+str(秒%分钟秒)+'s'
    return str(秒//小时秒)+'h '+str((秒%小时秒)//分钟秒)+'m'
