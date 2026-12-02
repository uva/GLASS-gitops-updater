GLASS-gitops-updater
=

The `GLASS-gitops-updater` provides an HTTP API for updating YAML files stored in a git-repository.
You can use this when you're using gitops software on your Kubernetes cluster like Argo CD or Flux.
It's compatible with GitHub, GitLab and Bitbucket Cloud and can also do some tricks when you want to deploy review apps.
Besides that, the provider Helm chart also helps you out when you want to store the needed tokens within an
Azure Key Vault.

Overview
-
Idea is simple: you provide configuration when you deploy the `GLASS-gitops-updater`, probably using the Helm values.
You can provide multiple configuration lines which are identified by a unique name.
Next to a name, every configuration line has a handler, a provider and some additional config (like a secret and path).
The chosen handler will determine the behaviour of your call.

Setup
-
Basically you need to install the provided Helm chart to a Kubernetes server to make the application available.
In the near future we will make the required Docker container and Helm chart publicly available. For now you need
to build it yourselves. You can do it, you're a great engineer!

For now, we will assume the updater is available somewhere on: `https://your-domain.com/gitops-updater`

GitHub provider
-
When configuring a GitHub provider, the configuration will look similar to the example below. You will need to create
a GitHub Personal Access Token (PAT) on the relevant settings page: https://github.com/settings/tokens

Make sure you grant sufficient permissions (`repo`) and make sure the PAT is available to the Docker container running
the `GLASS-gitops-updater` as a mounted file. You can achieve this by mounting a secret,
possibly using the Azure Key Vault.
```yaml
providers:
  - name: my-github-repo
    repository: example/repo
    branch: main
    type: GitHub
    tokenPath: /mnt/secrets/gitops-updater-github-token
```

Bitbucket Cloud provider
-
When configuring a Bitbucket Cloud provider, the configuration will look similar to the example below.
You will need a repository access token with repository Read and Write permissions.
Bitbucket Data Center/Server is not supported.

Make sure the token is available to the Docker container as a mounted file, just like the GitHub PAT.
Azure Key Vault is optional; when using it with the provided chart, add the token name to `azure.secrets`.
```yaml
providers:
  - name: my-bitbucket-repo
    repository: example/repo # workspace/repository-slug
    branch: main
    type: Bitbucket
    tokenPath: /mnt/secrets/gitops-updater-bitbucket-token
```

Alternatively, use an [API token](https://support.atlassian.com/bitbucket-cloud/docs/using-api-tokens/)
with both `read:repository:bitbucket` and `write:repository:bitbucket` scopes. In that case, add
`email: automation@example.com` to the provider configuration, using the token owner's Atlassian account email.
Leave `email` out when using a repository access token.

To use this provider with the Argo CD example below, set `provider: my-bitbucket-repo` in the handler configuration.
The branch must already exist and allow commits from the token owner. Updates are committed directly to that branch.

Only regular UTF-8 files are supported; symlinks, executable files and Git LFS files are not supported.
Run updates to the same branch sequentially: the branch-change check and commit are not atomic.
After a network failure, check whether the commit succeeded before retrying.

Argo CD handler
-
When you configure a configuration line like below, you will be able to update an Argo CD YAML file.
```yaml
config:
  - name: example-name
    path: directory/manifest.yaml
    secretPath: /mnt/secrets/gitops-updater-secret
    handler: argocd
    provider: my-github-repo
```
Given this configuration, the GET-call that should be executed looks like this:
```sh
curl -s https://your-domain.com/gitops-updater?name=example-name&version=1.0.1&secret=very-secret
```
The `argocd`-handler will validate if the secret matches the secret provided in the configuration. After that
it will retrieve the file `directory/manifest.yaml` and expect a file that looks a bit like this:
```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: example-name
  namespace: argocd
  finalizers:
  - resources-finalizer.argocd.argoproj.io
spec:
  project: default

  source:
    repoURL: my-repository.com
    chart: my/chart
    targetRevision: 1.0.0

    helm:
      values: |
        some: value

  destination:
    server: https://kubernetes.default.svc
    namespace: some-namespace

  syncPolicy:
    automated:
      prune: true
    syncOptions:
    - CreateNamespace=true
```
Please note that the value of `metadata.name` should match the name of the configuration line. When the secret
matches, the file exists and the name matches, it will retrieve the current version (`1.0.0`) and to a semver-comparison.
Only when the requested version (`1.0.1`) is higher than the current one, it will perform a commit where it updates the version.

Hooks (since 0.13.0)
-----
After the completion of an update, gitops-updater can execute hooks. You can use these hooks to perform additional actions after an update has been completed.

### ArgoCD application refresh
Create a hook with the type `argocd-application-refresh`. This hook will send an API request to ArgoCD to refresh the specified application. This allows you to replace the webhooks from GitHub or GitLab to ArgoCD.

Create an apiKey for an ArgoCD user and mount it (in the example below to `/mnt/secrets/argo-update-token`).

Next, you can extend the config like this:
```yaml
config:
  - name: example-name
    path: directory/manifest.yaml
    secretPath: /mnt/secrets/gitops-updater-secret
    handler: argocd
    provider: my-github-repo
    hooks: [argocd-dev-refresh]

hooks:
  - name: argocd-dev-refresh
    type: argocd-application-refresh
    apiUrl: https://argo-cd.my.domain.com/api/v1
    applicationName: my-argoproj-development
    tokenPath: /mnt/secrets/argo-update-token
```

### ArgoCD directory handler (since 0.15.0)
You can prevent a lot of similar configurations using the same pattern by using the `argocd-directory` handler. This handler will allow you to provide the application dynamically using a GET-parameter.

Example:
```yaml
config:
  - name: example-name
    path: directory
    secretPath: /mnt/secrets/gitops-updater-secret
    handler: argocd-directory
    provider: my-gitlab-repo
    hooks: []
```

If you call the gitops-updater like this:
```sh
curl -s https://your-domain.com/gitops-updater?name=example-name&application=my-app&version=1.0.1&secret=very-secret
```

It will update the ArgoCD application named `my-app` in `directory/my-app.yaml`. 