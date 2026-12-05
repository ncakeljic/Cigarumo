<script>
  import { page } from '$app/state';
  import CigarDetail from '$lib/CigarDetail.svelte';
</script>

<div class="page"><CigarDetail id={page.params.id} /></div>
