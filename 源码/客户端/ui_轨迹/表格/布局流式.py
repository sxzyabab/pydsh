from .布局生成 import 派生轨迹布局#当前布局

__all__=['追加轨迹流式布局']

def 追加轨迹流式布局(轮次列表,流式,最后下标):
    '把变化中的 in-flight 助手单元格接到已定稿布局上'
    if 流式 is None:
        return 轮次列表
    部分=派生轨迹布局({'nodes':[],'partial':流式,'runningCalls':[]})
    if len(部分)==0:
        return 轮次列表
    流式轮=部分[0]
    流过={
        'turn':流式轮['turn'],
        'groups':[{
            'title':组['title'],
            **({'description':组['description']} if 'description' in 组 else {}),
            'cells':[{**格,'index':格['index']+最后下标} for 格 in 组['cells']],
        } for 组 in 流式轮['groups']],
    }
    回合下标=-1
    for 位,轮次 in enumerate(轮次列表):
        if 轮次['turn']==流过['turn']:
            回合下标=位
            break
    #同一回合按组标题合并，流式 callId 盖过已定稿的同名调用；没有该回合就接到末尾
    if 回合下标==-1:
        return list(轮次列表)+[流过]
    当前=轮次列表[回合下标]
    组列表=list(当前['groups'])
    for 流组 in 流过['groups']:
        组下标=-1
        for 位,组 in enumerate(组列表):
            if 组['title']==流组['title']:
                组下标=位
                break
        if 组下标==-1:
            组列表.append(流组)
            continue
        组=组列表[组下标]
        流式调用=set(格['callId'] for 格 in 流组['cells'] if 格.get('callId') is not None)
        组列表[组下标]={
            'title':流组['title'],
            **({'description':流组['description']} if 'description' in 流组 else {}),
            'cells':[格 for 格 in 组['cells'] if not 格.get('requestOnly') and (格.get('callId') is None or 格['callId'] not in 流式调用)]+流组['cells'],
        }
    更新=list(轮次列表)
    更新[回合下标]={'turn':当前['turn'],'groups':组列表}
    return 更新
