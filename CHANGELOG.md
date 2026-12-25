# Changelog

## [0.1.3](https://github.com/ramboz/hopper/compare/v0.1.2...v0.1.3) (2026-12-25)


### Bug Fixes

* **publish:** say in the draft when the slice was left unfinished ([84bf0c4](https://github.com/ramboz/hopper/commit/84bf0c412ac7b90ccc4a24b3725153c105af766e))


### Documentation

* **runs:** draft the 003-03 host check report ([6d4a5f1](https://github.com/ramboz/hopper/commit/6d4a5f11ca6600b7149ed00e91613029635b4af3))
* **runs:** record the Copilot CLI and Codex wakes for 003-03 ([3be6912](https://github.com/ramboz/hopper/commit/3be691278d5697681a38f164f71e68199804b79a))
* **skill:** say a passed-on token must be set in Codex's config too ([bd2d07a](https://github.com/ramboz/hopper/commit/bd2d07a744a54406ee30ba909f23c1cd323cc658))
* **skill:** say Codex schedules from the desktop app, with env in config.toml ([243856b](https://github.com/ramboz/hopper/commit/243856b21919a7e733513a4f59b73a47cfb819ad))
* **specs:** mark 003-03 done on the owner's acceptance ([0e2f72d](https://github.com/ramboz/hopper/commit/0e2f72df8d30f6b40fe597c1bd2bb225971f3a5d))

## [0.1.2](https://github.com/ramboz/hopper/compare/v0.1.1...v0.1.2) (2026-12-23)


### Bug Fixes

* **skill:** find the installed hopper CLI on Codex and Copilot CLI ([#11](https://github.com/ramboz/hopper/issues/11)) ([24deea0](https://github.com/ramboz/hopper/commit/24deea0cf5179e8fa9a1f9e84d1e62e59f6df1a1))

## [0.1.1](https://github.com/ramboz/hopper/compare/v0.1.0...v0.1.1) (2026-12-22)


### Bug Fixes

* **skill:** make each wake prompt go through the hopper skill ([075c9e6](https://github.com/ramboz/hopper/commit/075c9e6ff98f1f223e5b9229458213489b5df6e0))

## 0.1.0 (2026-12-22)


### Features

* **claim:** claim a slice with a create-only branch push ([3c71e85](https://github.com/ramboz/hopper/commit/3c71e8514b26a2131605f1548c8fa0d536bb3d23))
* **claims:** list claim branches and what they hold ([db682af](https://github.com/ramboz/hopper/commit/db682aff239c5d51b140f7b6b6b889cbd7a7e036))
* **next:** report the slice a pass would take ([ca1beb3](https://github.com/ramboz/hopper/commit/ca1beb3389eacd7cca0c75db3df0c09d7f0e1c4f))
* **packaging:** build host packages for Claude Code, Codex and Copilot ([7f32016](https://github.com/ramboz/hopper/commit/7f32016fcb7b206b4e567974f258cfec10fdf77e))
* **publish:** open a draft pull request for a passed run ([692bad9](https://github.com/ramboz/hopper/commit/692bad9d985ae75068367660da00d5434b23fdcf))
* **release:** delete an empty claim branch on request ([25feb2f](https://github.com/ramboz/hopper/commit/25feb2f9ae645f89d3a8557c57d6ccae67e2fad8))
* **release:** release with release-please and per-host zips ([11b201d](https://github.com/ramboz/hopper/commit/11b201d153957590537bfd844f54135f5b4fae11))
* **release:** tell a remote refusal from a move, list only slice ids ([0e4300f](https://github.com/ramboz/hopper/commit/0e4300f8fcf803b5e5f610818a73c242e905dc63))
* **run:** refuse a pass whose worker would load other jig or servo versions ([#9](https://github.com/ramboz/hopper/issues/9)) ([893a6a1](https://github.com/ramboz/hopper/commit/893a6a173a36e9720e2593b347c243caab867267))
* **run:** run one dispatch pass with hopper run --once ([832847c](https://github.com/ramboz/hopper/commit/832847c96eb98f644edf744088916679ad1c8c20))


### Bug Fixes

* **next:** treat a blank HOPPER_JIG as unset, refuse a malformed one ([b5a8303](https://github.com/ramboz/hopper/commit/b5a83038499079791d81cae13898a4b3af7d3cac))
* **publish:** open drafts through GitHub's REST API, not gh pr ([6e34685](https://github.com/ramboz/hopper/commit/6e34685d21b074c2e1a198ee58aeea966ab9fd5e))
* **publish:** record a git failure after servo's pass as push-failed ([66973e4](https://github.com/ramboz/hopper/commit/66973e427b8a80a141577c39b34e1ad08beeea16))
* **release:** keep CI green after the first release is merged ([58f2438](https://github.com/ramboz/hopper/commit/58f24381b41a6ddd7ec7c6d568b1f490fe9c2d9f))
* **release:** match only the footer form when checking for a version override ([02c330d](https://github.com/ramboz/hopper/commit/02c330d7c463bb2a417f03ef2161f7fd39445099))
* **release:** propose v0.1.0 as the first release ([ae2310e](https://github.com/ramboz/hopper/commit/ae2310e1298117b35a66b3feb3bfcc9722945d80))
* **run:** give the worker named variables, not the caller's environment ([#7](https://github.com/ramboz/hopper/issues/7)) ([dbe162c](https://github.com/ramboz/hopper/commit/dbe162c3f3589d22338b85d3eadea9e7f58d7f30))
* **run:** run servo's whole multi-line launch command ([e71f124](https://github.com/ramboz/hopper/commit/e71f124737eec396ba89ecb85eb1cd662621cb55))
* **run:** stamp each pass record line with the time it is written ([4910072](https://github.com/ramboz/hopper/commit/4910072c09e6f57745a6d56f7351196881c8d0bc))


### Documentation

* **release:** defer multi-repo projects as a fast follow ([388eb36](https://github.com/ramboz/hopper/commit/388eb36d80eb08f66058b6f439e4893d8fa88cda))
* **release:** record the owner's multi-repo decisions ([1b24c5f](https://github.com/ramboz/hopper/commit/1b24c5f00e6958e58b29bacf00ee0e1b37b4603c))
* **release:** three hosts, packaging scope and proposed appetite ([75e75e1](https://github.com/ramboz/hopper/commit/75e75e1cf071d79f344f79e019e65e40428cf307))
* **skill:** give each host a full wake recipe, and name claims and release ([44c5d6f](https://github.com/ramboz/hopper/commit/44c5d6f61abf11eb6d05ea4fb57f4672d61808d2))
* **specs:** add spend release and run id ACs to draft slice 001-03 ([6df464c](https://github.com/ramboz/hopper/commit/6df464ce3e1737dc9093b48e0450e5caf990d7a3))
* **specs:** add the proposed pass record shape to draft 001-03 ([d29a7ac](https://github.com/ramboz/hopper/commit/d29a7acb37f39064909918c3514ecb37af34cbb6))
* **specs:** draft 001-04, publish a passed run as a draft PR ([#3](https://github.com/ramboz/hopper/issues/3)) ([dbfc015](https://github.com/ramboz/hopper/commit/dbfc01521694671c0cb48c9d3cc3a80a9849f4f7))
* **specs:** draft spec 002 and add multi-host ACs to 001-03 ([1875ec6](https://github.com/ramboz/hopper/commit/1875ec6446fa2541094c6413846fd2a49ca99875))
* **specs:** draft spec 003, wake recipes and releasing stale claims ([538d1eb](https://github.com/ramboz/hopper/commit/538d1eb77c67d99dcb4be0b35c171ab51c344c82))
* **specs:** mark 003-01 and 003-02 done ([5985ce4](https://github.com/ramboz/hopper/commit/5985ce47802509f70639b8c7a4be2bcbefac3b9c))
* **specs:** mark slice 001-01 done ([9643421](https://github.com/ramboz/hopper/commit/964342101b9b977d607438b19c7935aecae24503))
* **specs:** mark slice 001-01 ready ([1431397](https://github.com/ramboz/hopper/commit/1431397e8c99b39e80cd26cdd3214ce4ba782f16))
* **specs:** mark slice 001-02 ready ([954e0ce](https://github.com/ramboz/hopper/commit/954e0ceecaa1437fc141f9ecbef1d80d68671c09))
* **specs:** mark slice 001-02 ready on the owner's approval ([a036010](https://github.com/ramboz/hopper/commit/a03601056779b3b2f8b07a2fcdc1316da34a713f))
* **specs:** mark slice 001-03 done ([e6914fe](https://github.com/ramboz/hopper/commit/e6914fefbc3d609e94d8e7cbb1d74bc129f6765f))
* **specs:** mark slice 001-03 ready ([30bf9e4](https://github.com/ramboz/hopper/commit/30bf9e439a69ba9fa45721acabbec7f468f96f69))
* **specs:** mark slice 001-04 done ([1df45d7](https://github.com/ramboz/hopper/commit/1df45d76e315a099abe1ba95de58b86d9742461e))
* **specs:** mark slice 001-04 ready ([edbb4f8](https://github.com/ramboz/hopper/commit/edbb4f80901649703100f8d96b3577d1a2bf4b63))
* **specs:** mark slice 002-02 done ([2594eef](https://github.com/ramboz/hopper/commit/2594eeff82cefa7a2e92d1e8c42898d63fc5f100))
* **specs:** mark spec 002 ready on the owner's approval ([78fd837](https://github.com/ramboz/hopper/commit/78fd8378588dbce6339e110f352184a3a031953a))
* **specs:** mark spec 003 ready on the owner's approval ([8268864](https://github.com/ramboz/hopper/commit/82688646fd2416491ac88c72f93adca473b2a646))
* **specs:** record the owner's wait and launch-failed decisions ([aedca2a](https://github.com/ramboz/hopper/commit/aedca2a5bb5312616d64aa226321e7da70713905))
* **specs:** reshape 001-03 around servo's launch gate ([ab86715](https://github.com/ramboz/hopper/commit/ab867151748a0d9c51db8835fe0c1b579b67b7cb))
* **specs:** run servo's printed command as-is in draft 001-03 ([84e5b35](https://github.com/ramboz/hopper/commit/84e5b357669a190bd3a0bddfc4bdefabae4289e6))
* **specs:** say 001-04 opens drafts through the REST API ([93040e6](https://github.com/ramboz/hopper/commit/93040e6e10a7ebffe004dea542f890033ae591c6))
* **specs:** take the run id from servo's launch command in 001-03 ([bba6ae4](https://github.com/ramboz/hopper/commit/bba6ae42742c3a7d6773ed0d516964bc21e24e62))
