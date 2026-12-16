'`sessionListMetadata` 投影单元。记录会话是否还没开过轮次，以及最近一次人类提示的时刻'

__all__=['空列表元数据','生成列表元数据初值','应用列表元数据','生成列表元数据视图','列表元数据投影定义']

空列表元数据={'blank':True,'lastPromptAt':None}#还没有任何轮次，也没有人类提示


def 生成列表元数据初值(会话头=None):
    '折叠初始状态。会话头不参与初值'
    return 空列表元数据#调用方共用这一份，不能就地改


def 应用列表元数据(状态,事件):
    '没有 turn/start 之前都算空白；最近人类提示时刻取 user/message 且来源为 user 的事件时间'
    类型=事件['type']
    还有空白=状态['blank'] and 类型!='turn/start'
    上次提示时刻=状态['lastPromptAt']
    if 类型=='user/message':
        数据=事件['data'] if 'data' in 事件 else {}
        来源=数据['source'] if 'source' in 数据 else {}
        if 来源['kind']=='user':#kind 为 user 才是人类提示
            上次提示时刻=事件['time']
    if 还有空白==状态['blank'] and 上次提示时刻==状态['lastPromptAt']:
        return 状态#两项没变就交回同一对象
    return {'blank':还有空白,'lastPromptAt':上次提示时刻}


def 生成列表元数据视图(状态):
    'wire 视图与折叠状态同值'
    return 状态


列表元数据投影定义={
    'key':'sessionListMetadata',
    'stateVersion':1,
    'stateSchema':None,#登记表把 stateSchema 当可调用校验器，这里没有现成校验器
    'init':生成列表元数据初值,
    'apply':应用列表元数据,
    'wire':{'viewSchema':None,'view':生成列表元数据视图},
}
