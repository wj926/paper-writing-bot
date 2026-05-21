# Fast Recovery for Multi-Robot Plans

## Introduction

We propose a simple yet effective method — based on causal isolation — that solves the multi-robot replanning problem. Our method partitions tasks into independent clusters, and the bad guy (a failed robot) only affects its own cluster: this is minimal modification to existing planners, and it is very robust, and it guarantees that unaffected robots keep working without complex tooling while the system continues to make progress across all remaining clusters in the team.
