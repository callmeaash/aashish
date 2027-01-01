---
title: How an S3 upload starts a Glue job
date: 2027-01-01
summary: S3 cannot start a Glue job directly, and neither can an EventBridge rule. The upload becomes an event, a rule matches it, and the rule starts a Glue workflow that runs the job. The full path, with the settings that are easy to miss.
tags: [aws, s3, eventbridge, glue]
draft: true
---

S3 cannot start a Glue job directly, and neither can an EventBridge rule. The upload becomes an event, a rule matches it, and the rule starts a Glue workflow that runs the job.

A common setup: a file lands in a raw folder every morning and a job has to clean it. The job should start when the file arrives, with **no schedule and no waiting**.

## The path of one file

```flow
S3 (raw/) > *EventBridge (rule) > Glue workflow (event trigger) > Glue job (clean) > S3 (curated/)
One upload becomes one event. The rule passes it to the workflow, and the workflow runs the job.
```

There are three things to set up: the bucket has to send its events, a workflow has to wait for them, and a rule has to connect the two.

## 1. Let the bucket send events

A bucket does not send anything to EventBridge until that is switched on. In the S3 console, open the bucket, go to **Properties**, find **Event notifications**, and under **Amazon EventBridge** set "Send notifications to Amazon EventBridge for all events in this bucket" to **On**.

The same from the command line:

```bash
aws s3api put-bucket-notification-configuration \
  --bucket my-lake \
  --notification-configuration '{ "EventBridgeConfiguration": {} }'
```

The change takes about five minutes to apply. An upload made right after switching it on may not produce an event.

## 2. A workflow that waits for an event

A rule in EventBridge can start a Glue *workflow*, but "Glue job" is not in its list of targets. So the job goes inside a workflow, and the workflow gets a start trigger of type `EVENT`.

```bash
aws glue create-workflow --name clean-raw-files

aws glue create-trigger \
  --workflow-name clean-raw-files \
  --name on-new-file \
  --type EVENT \
  --event-batching-condition BatchSize=1,BatchWindow=300 \
  --actions JobName=clean-raw
```

`BatchSize` is how many events the trigger collects before it starts the workflow. `BatchWindow` is how many seconds it waits at most after the first event. It can be left out, and then it is 900 seconds, which is also the largest value allowed. The workflow starts when either limit is reached.

## 3. The rule that connects them

The rule looks at every event from S3 and keeps only new objects in one bucket and one folder.

```json event pattern
{
  "source": ["aws.s3"],
  "detail-type": ["Object Created"],
  "detail": {
    "bucket": { "name": ["my-lake"] },
    "object": { "key": [{ "prefix": "raw/" }] }
  }
}
```

The target of the rule is the workflow. The rule needs a role that is allowed to call `glue:notifyEvent` on that workflow, because that call is how EventBridge hands the event over.

## Things that are easy to miss

- **The folder filter is not optional.** Without the `prefix` line, the cleaned file written to `curated/` is also a new object in the same bucket, so the job starts again, forever.
- **Many files at once.** With `BatchSize=1`, ten files uploaded together mean ten starts. A job allows one run at a time by default, and a start beyond that limit returns an error. A larger batch size with a short window turns the ten uploads into one run.
- **The event only starts the workflow.** The job should work out by itself which files are new, for example with job bookmarks, and not expect to be told the file name.
- **Delivery is not guaranteed.** The Glue documentation says so directly. A scheduled run once a day that picks up anything left over is a cheap safety net.

## Sources

- [Starting an AWS Glue workflow with an Amazon EventBridge event](https://docs.aws.amazon.com/glue/latest/dg/starting-workflow-eventbridge.html)
- [Enabling Amazon EventBridge for an S3 bucket](https://docs.aws.amazon.com/AmazonS3/latest/userguide/enable-event-notifications-eventbridge.html)
- [Amazon EventBridge targets](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-targets.html)
- [Comparison operators in event patterns](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-create-pattern-operators.html)
