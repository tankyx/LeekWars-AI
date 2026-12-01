def turn():
    out = []
    for nm in ('time', 'perf_counter', 'monotonic', 'process_time', 'perf_counter_ns'):
        try:
            import time
            f = getattr(time, nm)
            a = f(); x = 0
            for i in range(300000):
                x += i
            b = f()
            out.append('%s %r %r' % (nm, a, b - a))
        except Exception as ex:
            out.append('%s ERR %s' % (nm, str(ex)[:80]))
    try:
        import datetime
        out.append('dt %s' % datetime.datetime.now())
    except Exception as ex:
        out.append('dt ERR %s' % str(ex)[:80])
    Debug.log('CLK ' + ' | '.join(out) + ' | ops %d' % System.operations)
