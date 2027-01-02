# Feature flags

Feature flags let us ship code switched off and turn it on later without a deploy, which is nice because it decouples release from deploy and also lets product decide when things go live.

## Enable a flag in production

You can do this either in the Flagship web console or with the flagctl CLI. In the console you go to Projects > shop > Flags, find the flag, and flip the toggle for the environment, and then you also have to click Save at the bottom, otherwise nothing happens (people forget this a lot). With the CLI it's:

```sh
flagctl enable <flag-key> --env prod --confirm
```

The --confirm is only needed for prod. Note that enabling in prod affects all customers immediately, there is no gradual rollout unless you set a percentage first, which you can do in the console under Rollout or with `flagctl rollout <flag-key> --env prod --percent 10`.

## Check it

Open https://flags.internal.example/status/<flag-key> or run `flagctl on <flag-key> --env prod --dry-run` and it shows the state.

## Turn it off again

Same as above but the toggle the other way, or `flagctl disable <flag-key> --env prod --confirm`. More background on how we use flags is in [the flag guidelines](https://wiki.example.com/eng/feature-flags).
