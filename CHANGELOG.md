# Changelog

## [0.2.0](https://github.com/ramboz/hopper/compare/v0.1.2...v0.2.0) (2027-01-01)


### ⚠ BREAKING CHANGES

* **beside:** take the built-in browser out, and bring a script for Puppeteer (011-02) ([#73](https://github.com/ramboz/hopper/issues/73))
* **run:** the commands next, claim, claims, release and run --once are gone. Use hopper status and hopper run.

### Features

* **beside:** a command of the project beside the worker (011-01) ([#70](https://github.com/ramboz/hopper/issues/70)) ([9713c4b](https://github.com/ramboz/hopper/commit/9713c4b40ce0eff1f998c7590946a031d97beccd))
* **beside:** take the built-in browser out, and bring a script for Puppeteer (011-02) ([#73](https://github.com/ramboz/hopper/issues/73)) ([d334361](https://github.com/ramboz/hopper/commit/d3343613d58ce9ad2e7b4892cf06e2cac3651017))
* **browser:** run tests that need a browser in an unattended worker (008-01) ([#40](https://github.com/ramboz/hopper/issues/40)) ([96c0433](https://github.com/ramboz/hopper/commit/96c04338aca630ad50ceddda677f73a0de9acc89))
* **github:** take servo's check by its old or its new name (009-01) ([#45](https://github.com/ramboz/hopper/issues/45)) ([c7cf188](https://github.com/ramboz/hopper/commit/c7cf1880f212044a1a1f1ed9e394c1b92a83ad3b))
* **plugins-by-their-names:** jig under its plain name (010-01) ([#50](https://github.com/ramboz/hopper/issues/50)) ([39cf4e3](https://github.com/ramboz/hopper/commit/39cf4e300d5cc361c3bf837f58a0f82ed0baf160))
* **plugins-by-their-names:** servo from its plugin (010-02) ([#51](https://github.com/ramboz/hopper/issues/51)) ([df6a773](https://github.com/ramboz/hopper/commit/df6a773145b86fa02d8e63ea192e2a0ddffbd2bf))
* **release-candidate:** add `hopper --version`, and plain words for the commands of 0.1 (007-04) ([#29](https://github.com/ramboz/hopper/issues/29)) ([b0b7c38](https://github.com/ramboz/hopper/commit/b0b7c382bf87bfe55dea27310273500baacf776a))
* **release-candidate:** add pull request descriptions that explain the change (007-08) ([#34](https://github.com/ramboz/hopper/issues/34)) ([1404d1c](https://github.com/ramboz/hopper/commit/1404d1caf02d94ae65977526d861dcfa37521a40))
* **release-candidate:** an untried version of Claude Code is named (007-02) ([#26](https://github.com/ramboz/hopper/issues/26)) ([3a176a3](https://github.com/ramboz/hopper/commit/3a176a3665a31e076cb4da108549fd8a0664b1d2))
* **release-candidate:** the guide for a new project closes two more ways around the tests (007-05) ([#30](https://github.com/ramboz/hopper/issues/30)) ([10a8531](https://github.com/ramboz/hopper/commit/10a853181e12a88d8dc81d31c64fdd61a8b3bdbb))
* **release-candidate:** what is missing is said before anything is claimed (007-01) ([#25](https://github.com/ramboz/hopper/issues/25)) ([95cc9cd](https://github.com/ramboz/hopper/commit/95cc9cd1fd5bc8291c44b9eec74cd4905cf1d932))
* **run:** run workers behind walls and leave the verdict to servo ([#19](https://github.com/ramboz/hopper/issues/19)) ([a8d77d0](https://github.com/ramboz/hopper/commit/a8d77d0d8855c16ad871b53a187685422986117f))
* **setup:** give a new project the new names of the checks (009-02) ([#48](https://github.com/ramboz/hopper/issues/48)) ([129eb1a](https://github.com/ramboz/hopper/commit/129eb1aee952177a30ffc1f474054f1ca144fd30))
* **worker:** a project can have Copilot build its slices (012-01) ([#80](https://github.com/ramboz/hopper/issues/80)) ([01c3479](https://github.com/ramboz/hopper/commit/01c34798326eeefdf264bfeba91e0ebe8ee3a647))


### Bug Fixes

* **behind:** take a moved file with a worker's change as a conflict, with any git ([#60](https://github.com/ramboz/hopper/issues/60)) ([07f02ab](https://github.com/ramboz/hopper/commit/07f02ab6f6477cafef37d2debab49b93c920ccdd))
* **browser:** keep a broken browser from reading other programs' environment (008-01) ([#41](https://github.com/ramboz/hopper/issues/41)) ([41b6db6](https://github.com/ramboz/hopper/commit/41b6db6b266b02bd743fd9916ede7c8a61da030e))
* **packages:** a script of the setup skill keeps its right to be run ([#69](https://github.com/ramboz/hopper/issues/69)) ([8006f68](https://github.com/ramboz/hopper/commit/8006f6802854769398bb5a42af191b1a83cea6e0))
* **publish:** say in the draft when the slice was left unfinished ([84bf0c4](https://github.com/ramboz/hopper/commit/84bf0c412ac7b90ccc4a24b3725153c105af766e))
* **release-candidate:** pull request titles that the usual check refuses (007-07) ([#36](https://github.com/ramboz/hopper/issues/36)) ([7bd4e05](https://github.com/ramboz/hopper/commit/7bd4e053e64d87f93fd7c376ac96d84e8d2cb0e4))
* **release-candidate:** the advice to merge while another check on GitHub fails or runs (007-06) ([#35](https://github.com/ramboz/hopper/issues/35)) ([fb39ad9](https://github.com/ramboz/hopper/commit/fb39ad9fae04a42e33d77d71a401da60a15d13f1))
* **release-candidate:** the missing reason in `hopper status` when a worker didn't start (007-03) ([#27](https://github.com/ramboz/hopper/issues/27)) ([863c323](https://github.com/ramboz/hopper/commit/863c3232922108e1f30632c68599c5b4cecf4ea1))
* **run:** say what to do if the project has no remote origin ([#57](https://github.com/ramboz/hopper/issues/57)) ([24927e5](https://github.com/ramboz/hopper/commit/24927e5798541d8ccd66eca0fbbfaa1de4f05f45))
* **run:** wait an hour for a check, and take a step again when GitHub can't be reached ([#75](https://github.com/ramboz/hopper/issues/75)) ([f072c2f](https://github.com/ramboz/hopper/commit/f072c2f53ab115ebcb765292171aabdeefa384cc))
* **setup:** suggest .claude/ and .mcp.json as the owner's files ([#61](https://github.com/ramboz/hopper/issues/61)) ([707a56a](https://github.com/ramboz/hopper/commit/707a56a652cba834dbcbb779f78d155b35b67003))
* **status:** forget the reason of a failed start once the slice is no longer ready ([#53](https://github.com/ramboz/hopper/issues/53)) ([82d4667](https://github.com/ramboz/hopper/commit/82d466710a822d2740046d9315c10e967d13edd8))


### Documentation

* **agents:** say that no slice is ready to build ([#63](https://github.com/ramboz/hopper/issues/63)) ([b5fd302](https://github.com/ramboz/hopper/commit/b5fd302b8c35e93252f474b32aea635103eb112a))
* **decisions:** a worker may be Copilot (0010) ([#77](https://github.com/ramboz/hopper/issues/77)) ([35b2a18](https://github.com/ramboz/hopper/commit/35b2a18af90d8173e39f70c66fa310b041e14719))
* **decisions:** say in 0007 that a broken browser sees the names of all files ([#42](https://github.com/ramboz/hopper/issues/42)) ([b2dd058](https://github.com/ramboz/hopper/commit/b2dd058d10bcfe8c820b8ab8b073f8d032931ef4))
* **lean:** say what is true now ([#43](https://github.com/ramboz/hopper/issues/43)) ([4f92ea3](https://github.com/ramboz/hopper/commit/4f92ea3f6d9494cb82ed985774b0ba786255db46))
* **readme:** install from the pegboard, and run hopper in a terminal ([#56](https://github.com/ramboz/hopper/issues/56)) ([4d6efab](https://github.com/ramboz/hopper/commit/4d6efabe36fff08c2c12061eca8c87422691040b))
* **readme:** plugins first, and a hidden folder for what a terminal needs ([#55](https://github.com/ramboz/hopper/issues/55)) ([2968431](https://github.com/ramboz/hopper/commit/2968431d8d043e23feefc5ffb3c8eed885dbac1a))
* **runs:** draft the 003-03 host check report ([6d4a5f1](https://github.com/ramboz/hopper/commit/6d4a5f11ca6600b7149ed00e91613029635b4af3))
* **runs:** record the Copilot CLI and Codex wakes for 003-03 ([3be6912](https://github.com/ramboz/hopper/commit/3be691278d5697681a38f164f71e68199804b79a))
* **setup:** say when turning an old plugin off is enough ([#52](https://github.com/ramboz/hopper/issues/52)) ([6ba30e8](https://github.com/ramboz/hopper/commit/6ba30e85b9a422f187089f7131dafd9686a6a927))
* **skill:** say a passed-on token must be set in Codex's config too ([bd2d07a](https://github.com/ramboz/hopper/commit/bd2d07a744a54406ee30ba909f23c1cd323cc658))
* **skill:** say Codex schedules from the desktop app, with env in config.toml ([243856b](https://github.com/ramboz/hopper/commit/243856b21919a7e733513a4f59b73a47cfb819ad))
* **specs:** add the acceptance tests for tests that need a browser (008-01) ([#39](https://github.com/ramboz/hopper/issues/39)) ([4105b55](https://github.com/ramboz/hopper/commit/4105b55369c2c0aac7c1b9055b0a572d0c5788c3))
* **specs:** correct a number in the notes of slice 011-02 ([#74](https://github.com/ramboz/hopper/issues/74)) ([7a58740](https://github.com/ramboz/hopper/commit/7a587408bcdbe144120e7ae216c6e7d5d3f89cf9))
* **specs:** mark 003-03 done on the owner's acceptance ([0e2f72d](https://github.com/ramboz/hopper/commit/0e2f72df8d30f6b40fe597c1bd2bb225971f3a5d))
* **specs:** pictures for the review (011-03) ([#67](https://github.com/ramboz/hopper/issues/67)) ([3451e4b](https://github.com/ramboz/hopper/commit/3451e4b4f8288dd53990e300fdf9ca4ab347493f))
* **specs:** plan a browser beside the worker ([#24](https://github.com/ramboz/hopper/issues/24)) ([195a8a4](https://github.com/ramboz/hopper/commit/195a8a4db2faace254fe86856510d2271dc600a3))
* **specs:** plan Copilot as a worker (012) ([#79](https://github.com/ramboz/hopper/issues/79)) ([06222fd](https://github.com/ramboz/hopper/commit/06222fdf95cc72c2f243f487f90a431a97f4979c))
* **specs:** plan pull requests that explain themselves, and two fixes (007-06 to 007-08) ([#28](https://github.com/ramboz/hopper/issues/28)) ([780ec1c](https://github.com/ramboz/hopper/commit/780ec1c969a98987d0d21e4fd8529e05cbbccfff))
* **specs:** plan the first wave of the release candidate ([#21](https://github.com/ramboz/hopper/issues/21)) ([dc76541](https://github.com/ramboz/hopper/commit/dc76541c319d57758e18d8b71776e0bd26553e07))
* **specs:** plan the new names of servo's results, and name the checks ([#44](https://github.com/ramboz/hopper/issues/44)) ([1378fd0](https://github.com/ramboz/hopper/commit/1378fd0fde56ddf9c3139c624688016430bde2f2))
* **specs:** plan the new names of the checks for new projects (009-02) ([#47](https://github.com/ramboz/hopper/issues/47)) ([fe2ce83](https://github.com/ramboz/hopper/commit/fe2ce83cea75787cce7a093ab75d720f3d8d8b68))
* **specs:** plan to find jig by its plain name, and servo as a plugin (010) ([#49](https://github.com/ramboz/hopper/issues/49)) ([1e322b2](https://github.com/ramboz/hopper/commit/1e322b287fee2b075c03a766254109b5b556a921))
* **specs:** plan to take out the line about an untried Claude Code (007-02) ([#32](https://github.com/ramboz/hopper/issues/32)) ([ef462bc](https://github.com/ramboz/hopper/commit/ef462bc483f3b8a44c27f6d27160caddda7c976c))
* **specs:** plan to take out the plain words for hopper 0.1 (007-04) ([#33](https://github.com/ramboz/hopper/issues/33)) ([453659f](https://github.com/ramboz/hopper/commit/453659f38442dc5d6b2ba57176574374526ac3ef))
* **specs:** raise the size limit of hopper to 1550 lines (008-01) ([#37](https://github.com/ramboz/hopper/issues/37)) ([174f3fa](https://github.com/ramboz/hopper/commit/174f3fa7021b2b279e73ae04d94128e7540d12d2))
* **specs:** raise the size limit of hopper to 1650 lines (008-01) ([#38](https://github.com/ramboz/hopper/issues/38)) ([f08c40b](https://github.com/ramboz/hopper/commit/f08c40bb05ac8f1e9d588a99a7a713888dff906f))
* **specs:** the browser goes out of hopper, with its acceptance tests (011-02) ([#71](https://github.com/ramboz/hopper/issues/71)) ([60ba43b](https://github.com/ramboz/hopper/commit/60ba43ba02d4ccf331a8f20decb0d0c862614801))
* **specs:** the project starts its own test environment (011) ([#65](https://github.com/ramboz/hopper/issues/65)) ([2cb2f3e](https://github.com/ramboz/hopper/commit/2cb2f3ea02c9c87340485e4ac674ae1ba6367f21))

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
